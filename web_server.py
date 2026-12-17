from flask import Flask, request, redirect, session, render_template, send_file, abort, flash
from pathlib import Path
import socket
import ctypes
import tempfile
import logging
from functools import wraps
import os
import sys
import json
import shutil
import subprocess
import threading
import time
import re
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from werkzeug.serving import make_server

CREATE_NO_WINDOW = 0
if os.name == "nt":
    CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW

from evo_encoder import encode_evo_payload
from evo_mapper import build_serverconfig, build_seasondefinition, ASSIST_KEYS, FREE
from server_content import (EVENT_FILES, supports_010, server_dirs, sync_content, selected_event,
                            merged_catalog, read_json, write_json, sha256)
from mod_catalog import mods_folder, register_installed_mod
from server_content import dedicated_release, supports_random_spawn

def resource_path(relative_path):
    """Path for bundled resources in PyInstaller and normal source mode."""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, relative_path)


def data_path(relative_path):
    """Writable path next to the exe/source folder."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, relative_path)


app = Flask(__name__, template_folder=resource_path("templates"))
app.secret_key = "change-this-secret-key"

SERVERS_DIR = data_path("servers")
PIDS_FILE = data_path("running_servers.json")
WATCHDOG_FILE = data_path("watchdog_restarts.json")
WATCHDOG_THREAD_STARTED = False
WEB_SERVER = None
WEB_SERVER_LOCK = threading.Lock()
WEB_STOP_REQUESTED = False
SERVER_OPERATIONS = threading.RLock()

def serialized(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        with SERVER_OPERATIONS:
            return fn(*args, **kwargs)
    return wrapper

def allowed_ports(data):
    for field in ("tcp_port", "udp_port", "http_port"):
        if not 1 <= int(data.get(field, 0)) <= 65535:
            raise ValueError("Invalid " + field)
    if int(data["tcp_port"]) == int(data["http_port"]):
        raise ValueError("Game TCP and HTTP ports must be different")

def free_ports(data):
    allowed_ports(data)
    for field, protocol in (("tcp_port", socket.SOCK_STREAM),
                            ("udp_port", socket.SOCK_DGRAM), ("http_port", socket.SOCK_STREAM)):
        with socket.socket(socket.AF_INET, protocol) as probe:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                probe.bind(("0.0.0.0", int(data[field])))
            except OSError as exc:
                raise ValueError(f"{field}: port {data[field]} is unavailable: {exc}") from exc

def running_dedicated_paths():
    """Identify actual game processes even if the saved PID file is stale."""
    if os.name != "nt":
        return set(), False
    import csv
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD,
                                                  wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
    kernel.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    output = subprocess.check_output(["tasklist", "/FI", "IMAGENAME eq AssettoCorsaEVOServer.exe",
                                     "/FO", "CSV", "/NH"], text=True, creationflags=CREATE_NO_WINDOW)
    paths, unknown = set(), False
    for row in csv.reader(output.splitlines()):
        if len(row) < 2 or row[0].lower() != "assettocorsaevoserver.exe":
            continue
        handle = kernel.OpenProcess(0x1000, False, int(row[1]))
        if not handle:
            unknown = True
            continue
        try:
            buffer = ctypes.create_unicode_buffer(32768)
            length = wintypes.DWORD(len(buffer))
            if kernel.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(length)):
                paths.add(os.path.normcase(os.path.abspath(buffer.value)))
            else:
                unknown = True
        finally:
            kernel.CloseHandle(handle)
    return paths, unknown

def archive_dedicated_log(server_id, data):
    """Kunos may truncate its log on every boot; keep the previous history."""
    old = Path(effective_log_file_path(server_id, data))
    if old.is_file() and old.stat().st_size:
        archive = Path(server_path(server_id)) / "log_history"
        archive.mkdir(exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        fd, name = tempfile.mkstemp(prefix=stamp + "-", suffix=".txt", dir=archive)
        os.close(fd)
        try:
            shutil.copy2(old, name)
        except Exception:
            os.unlink(name)
            raise

def allocate_ports():
    used_tcp, used_udp = set(), set()
    for folder in server_dirs(SERVERS_DIR):
        data = read_json(folder / "server.json")
        used_tcp.update(int(data.get(k, 0)) for k in ("tcp_port", "http_port"))
        used_udp.add(int(data.get("udp_port", 0)))
    for n in range(1000):
        data = {"tcp_port": 9700+n, "udp_port": 9700+n, "http_port": 8080+n}
        if data["tcp_port"] in used_tcp or data["http_port"] in used_tcp or data["udp_port"] in used_udp:
            continue
        try:
            free_ports(data)
            return data
        except ValueError:
            continue
    raise ValueError("No free default port combination found")

def validate_server(server_id, data):
    allowed_ports(data)
    folder = server_path(server_id)
    mode = data.get("game_type")
    if mode not in EVENT_FILES:
        raise ValueError("Unsupported event type")
    event = selected_event(folder, data)
    if event is None:
        raise ValueError("Select a valid track for this event type")
    if not 1 <= int(data.get("max_players", 0)) <= int(event["max_pit_slot"]):
        raise ValueError(f"Max Players must be between 1 and {event['max_pit_slot']} for this event")
    data = dict(data)
    data["event_name"] = event["event_name"]
    data["track_length"] = event["track_length"]
    if data.get("race_start_mode", "Standing_Grid") not in ("Standing_Grid", "RollingStart_Short", "RollingStart_Full"):
        raise ValueError("Invalid race start mode")
    if mode == "GameModeType_RACE_WEEKEND" and not event.get("is_rolling_start_allowed"):
        data["race_start_mode"] = "Standing_Grid"
    if mode == "GameModeType_FREEROAM":
        spawn = int(data.get("freeroam_spawn_park", 0))
        if spawn == -1 and not supports_random_spawn(folder):
            raise ValueError("Random spawn point requires Dedicated Server 0.10.2 or newer. Sync files or select a parking area.")
        if spawn != -1 and not 0 <= spawn < len(event.get("spawns", [])):
            raise ValueError("Select a valid Free Roam spawn")
        if data.get("freeroam_traffic_mode", "FreeRoamTrafficMode_Standard") not in ("FreeRoamTrafficMode_Standard", "FreeRoamTrafficMode_Realistic"):
            raise ValueError("Invalid traffic mode")
        if data.get("freeroam_traffic_quantity", "FreeRoamTrafficQuantity_Medium") not in tuple("FreeRoamTrafficQuantity_"+x for x in ("Off","Low","Medium","High")):
            raise ValueError("Invalid traffic quantity")
    for key in ASSIST_KEYS:
        if data.get(key, FREE) not in ("RacingSetting_ON", "RacingSetting_OFF", FREE):
            raise ValueError("Invalid assist: " + key)
    for key, default in (("stability_control", 0), ("damage_rate", 100)):
        if not 0 <= float(data.get(key, default)) <= 100:
            raise ValueError("Invalid percentage: " + key)
    if not data.get("cars"):
        raise ValueError("Select at least one car")
    return data


# ============================================================
# BASE PATH / CADDY SUPPORT
# ============================================================

class PrefixMiddleware:
    def __init__(self, app, prefix=""):
        self.app = app
        self.prefix = prefix.rstrip("/")

    def __call__(self, environ, start_response):
        if self.prefix:
            path = environ.get("PATH_INFO", "")
            if path.startswith(self.prefix):
                environ["SCRIPT_NAME"] = self.prefix
                environ["PATH_INFO"] = path[len(self.prefix):] or "/"
        return self.app(environ, start_response)


def url(path="/"):
    base = app.config.get("BASE_PATH", "")
    if not path.startswith("/"):
        path = "/" + path
    return base + path


@app.context_processor
def inject_base_path():
    return {"BASE_PATH": app.config.get("BASE_PATH", "")}


# ============================================================
# PID / PROCESSI
# ============================================================

def load_pids():
    if os.path.exists(PIDS_FILE):
        try:
            with open(PIDS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_pids(data):
    with open(PIDS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def is_pid_running(pid):
    if not pid:
        return False
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            text=True,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW
        )
        import csv
        return any(len(row) > 1 and row[0].lower() == "assettocorsaevoserver.exe" and row[1] == str(pid)
                   for row in csv.reader(out.splitlines()))
    except Exception:
        return False


def load_restart_log():
    return load_json_file(WATCHDOG_FILE, {})


def save_restart_log(data):
    with open(WATCHDOG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


@serialized
def start_server_process(server_id, data=None):
    """Start one EVO server and remember its current PID.

    The presence of the server id inside running_servers.json means:
    this server was intentionally running and should be restored/watchdogged.
    """
    if data is None:
        data = load_server(server_id)

    old_pid = load_pids().get(server_id)
    if old_pid and is_pid_running(old_pid):
        return old_pid
    if not data.get("custom_command"):
        data = validate_server(server_id, data)
        free_ports(data)
    archive_dedicated_log(server_id, data)
    command_line = build_start_command(server_id, data)

    proc = subprocess.Popen(
        command_line,
        cwd=server_path(server_id),
        creationflags=CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True
    )

    pids = load_pids()
    pids[server_id] = proc.pid
    save_pids(pids)
    return proc.pid


def restore_previous_running_servers():
    """Restart only servers that were previously marked as running.

    If the saved PID is still alive, nothing is done.
    If the PID is gone, the server is restarted and the new PID replaces the old one.
    """
    pids = load_pids()
    for sid, pid in list(pids.items()):
        if not os.path.exists(server_config_path(sid)):
            pids.pop(sid, None)
            continue
        if pid and is_pid_running(pid):
            continue
        try:
            data = load_server(sid)
            new_pid = start_server_process(sid, data)
            pids[sid] = new_pid
        except Exception:
            pass
    save_pids(pids)


def watchdog_loop():
    while True:
        cfg = app.config.get("CFG", {})
        interval = int(cfg.get("watchdog_interval_sec", 30) or 30)
        max_restarts = min(2, max(0, int(cfg.get("watchdog_max_restarts", 2) or 2)))
        window_sec = int(cfg.get("watchdog_window_min", 10) or 10) * 60
        now = time.time()

        if cfg.get("watchdog_enabled"):
            watchdog_check(now, max_restarts, window_sec)
        time.sleep(max(5, interval))

@serialized
def watchdog_check(now, max_restarts, window_sec):
    pids = load_pids()
    restart_log = load_restart_log()
    for sid, pid in list(pids.items()):
        if not re.fullmatch(r"server_\d+", sid) or not os.path.exists(server_config_path(sid)):
            pids.pop(sid, None)
            continue
        if pid and is_pid_running(pid):
            continue
        attempts = [t for t in restart_log.get(sid, []) if now - float(t) <= window_sec]
        if len(attempts) >= max_restarts:
            restart_log[sid] = attempts
            continue
        attempts.append(now)
        restart_log[sid] = attempts
        try:
            data = load_server(sid)
            pids[sid] = start_server_process(sid, data)
        except Exception:
            pass
    save_pids(pids)
    save_restart_log(restart_log)

def start_watchdog_thread_once():
    global WATCHDOG_THREAD_STARTED
    if WATCHDOG_THREAD_STARTED:
        return
    WATCHDOG_THREAD_STARTED = True
    t = threading.Thread(target=watchdog_loop, daemon=True)
    t.start()


# ============================================================
# PATH
# ============================================================

def server_path(server_id):
    if not re.fullmatch(r"server_\d+", str(server_id)):
        abort(404)
    return os.path.join(SERVERS_DIR, server_id)


def server_exe_path(server_id):
    return os.path.normpath(
        os.path.join(server_path(server_id), "AssettoCorsaEVOServer.exe")
    )


def server_config_path(server_id):
    return os.path.join(server_path(server_id), "server.json")


def load_json_file(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def server_result_dir(server_id, data=None):
    if data is None:
        data = load_json_file(server_config_path(server_id), {})

    configured = (data.get("results_path") or "").strip()
    if configured:
        return os.path.abspath(configured)

    return os.path.abspath(os.path.join(server_path(server_id), "result"))


def result_json_files(server_id, data=None):
    result_dir = server_result_dir(server_id, data)
    if not os.path.isdir(result_dir):
        return []

    files = []
    for name in os.listdir(result_dir):
        path = os.path.join(result_dir, name)
        if not os.path.isfile(path) or not name.lower().endswith(".json"):
            continue

        stat = os.stat(path)
        files.append({
            "name": name,
            "size": stat.st_size,
            "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime))
        })

    files.sort(key=lambda item: item["modified"], reverse=True)
    return files


def safe_result_json_path(server_id, filename):
    if os.path.basename(filename) != filename or not filename.lower().endswith(".json"):
        abort(404)

    result_dir = server_result_dir(server_id)
    path = os.path.abspath(os.path.join(result_dir, filename))

    if os.path.commonpath([result_dir, path]) != result_dir or not os.path.isfile(path):
        abort(404)

    return path


def quote_command_arg(value):
    value = str(value or "").strip()
    if not value:
        return ""
    if not any(ch.isspace() for ch in value) and '"' not in value:
        return value
    return '"' + value.replace('"', r'\"') + '"'


def default_log_file_path(server_id):
    return os.path.abspath(
        os.path.join(server_path(server_id), "serverConfig", "Assetto Corsa EVO Server.txt")
    )


def effective_log_file_path(server_id, data):
    return (data.get("log_file_path") or "").strip() or default_log_file_path(server_id)


def server_number(server_id):
    match = re.search(r"(\d+)$", str(server_id or ""))
    return int(match.group(1)) if match else 10**9


# ============================================================
# SERVER CONFIG
# ============================================================

def load_server(server_id):
    with open(server_config_path(server_id), "r", encoding="utf-8") as f:
        return json.load(f)


def save_server(server_id, data):
    write_json(server_config_path(server_id), data)


def create_default_server(server_id, cfg):
    p = server_path(server_id)
    result_path = os.path.abspath(os.path.join(p, "result"))

    os.makedirs(p, exist_ok=True)
    os.makedirs(result_path, exist_ok=True)

    num = int(server_id.split("_")[-1])

    return {
        "id": server_id,
        "name": f"Server {num}",

        "tcp_port": 9700 + num - 1,
        "udp_port": 9700 + num - 1,
        "http_port": 8080 + num - 1,
        "max_players": 8,
        "cycle": True,
        "launch_path": "",
        "netcode_update_interval": 55,

        "driver_password": "",
        "spectator_password": "",
        "admin_password": "admin",

        "pi_min": 0,
        "pi_max": 0,
        "property_1": [],
        "property_2": [],
        "property_3": [],
        "entry_list_server_url": "",
        "results_post_url": "",
        "token": "",
        "entry_list_path": "",
        "remote_entry_list_path": "",
        "remote_entry_list_last_download": "",
        "remote_entry_list_last_error": "",
        "results_path": result_path + "\\",
        "log_file_path": default_log_file_path(server_id),
        "extra_arguments": "",
        "tuning_type": "TuningAllowed",

        "type": "MultiplayerServerListSessionType_RANKED",

        "game_type": "GameModeType_PRACTICE",
        "year": 2024,
        "month": 8,
        "day": 15,
        "second": 0,
        "export_json": False,

        "track": "Imola",
        "layout": "GP",
        "event_name": "GP Time Attack",
        "track_length": 4909,

        "weather": "GameModeSelectionWeatherType_CLEAR",
        "weather_behavior": "GameModeSelectionWeatherBehaviour_STATIC",
        "initial_grip": "InitialGrip_GREEN",

        "cars": [
            {
                "car_name": "preset_m4gt3_mech_1",
                "ballast": 0,
                "restrictor": 0
            }
        ],

        "practice_length": 300,
        "practice_hour": 16,
        "practice_minute": 0,
        "practice_time_multiplier": 1,
        "practice_max_wait_to_box": 10,
        "practice_overtime": 10,

        "qualify_length": 300,
        "qualify_hour": 16,
        "qualify_minute": 0,
        "qualify_time_multiplier": 1,
        "qualify_max_wait_to_box": 10,
        "qualify_overtime": 10,

        "warmup_length": 300,
        "warmup_hour": 16,
        "warmup_minute": 0,
        "warmup_time_multiplier": 1,
        "warmup_max_wait_to_box": 10,
        "warmup_overtime": 10,

        "race_length": 300,
        "race_duration_type": "GameModeSelectionDuration_TIME",
        "race_hour": 16,
        "race_minute": 0,
        "race_time_multiplier": 1,
        "race_max_wait_to_box": 10,
        "race_overtime": 10,
        "min_waiting_for_players": 10,
        "max_waiting_for_players": 30,

        "mandatory_pitstop": False,
        "mandatory_pitstop_refuel": False,
        "mandatory_pitstop_tyre_change": False,
        "pit_window_time": 600,

        # Optional full command copied from the official Kunos launcher.
        # If empty, the manager generates -serverconfig and -seasondefinition normally.
        "custom_command": ""
    }


# ============================================================
# WEB START
# ============================================================

def run_web(cfg):
    global WEB_SERVER, WEB_STOP_REQUESTED
    os.makedirs(SERVERS_DIR, exist_ok=True)

    base_path = cfg.get("base_path", "").rstrip("/")

    app.config["CFG"] = cfg
    app.config["BASE_PATH"] = base_path
    app.secret_key = cfg.get("secret_key") or ("evo-manager-" + str(cfg.get("password", "admin")))

    app.config["SESSION_COOKIE_PATH"] = "/"
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # IMPORTANTE:
    # Secure=True solo se stai usando HTTPS pubblico dietro Caddy.
    # In locale HTTP deve essere False, altrimenti il login non resta salvato.
    public_url = cfg.get("public_url", "")
    use_https = public_url.startswith("https://")

    app.config["SESSION_COOKIE_SECURE"] = use_https

    from werkzeug.middleware.proxy_fix import ProxyFix

    if not hasattr(app, "_original_wsgi_app"):
        app._original_wsgi_app = app.wsgi_app

    app.wsgi_app = app._original_wsgi_app

    # 🔥 QUESTO RISOLVE TUTTO
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

    if base_path:
        app.wsgi_app = PrefixMiddleware(app.wsgi_app, base_path)

    if cfg.get("restore_running_on_startup"):
        restore_previous_running_servers()

    if cfg.get("watchdog_enabled"):
        start_watchdog_thread_once()

    http_server = make_server(cfg["host"], cfg["port"], app, threaded=True)
    with WEB_SERVER_LOCK:
        WEB_SERVER = http_server
        stop_requested = WEB_STOP_REQUESTED

    try:
        if not stop_requested:
            http_server.serve_forever()
    finally:
        http_server.server_close()
        with WEB_SERVER_LOCK:
            if WEB_SERVER is http_server:
                WEB_SERVER = None


def stop_web():
    """Stop the embedded web server without touching dedicated servers."""
    global WEB_STOP_REQUESTED
    with WEB_SERVER_LOCK:
        WEB_STOP_REQUESTED = True
        http_server = WEB_SERVER

    if http_server is not None:
        http_server.shutdown()


# ============================================================
# LOGIN
# ============================================================

@app.before_request
def bypass_auth_if_disabled():
    if app.config.get("CFG", {}).get("disable_auth"):
        session["ok"] = True


@app.route("/", methods=["GET", "POST"])
def login():
    if app.config.get("CFG", {}).get("disable_auth"):
        return redirect(url("/dash"))
    if request.method == "POST":
        if request.form.get("pw") == app.config["CFG"]["password"]:
            session["ok"] = True
            return redirect(url("/dash"))

    return render_template("login.html")


# ============================================================
# DASHBOARD
# ============================================================

@app.route("/dash")
def dash():
    if not session.get("ok"):
        return redirect(url("/"))

    pids = load_pids()
    servers = []

    for folder in server_dirs(SERVERS_DIR):
        sid = folder.name
        spath = str(folder)

        cfg_path = server_config_path(sid)

        if os.path.exists(cfg_path):
            data = load_server(sid)
        else:
            data = {"id": sid, "name": sid}

        pid = pids.get(sid)
        running = bool(pid and is_pid_running(pid))

        source_exe = Path(app.config["CFG"].get("evo_path", "")) / "AssettoCorsaEVOServer.exe"
        target_exe = Path(spath) / "AssettoCorsaEVOServer.exe"
        update_available = bool(source_exe.is_file() and target_exe.is_file() and
                                sha256(source_exe) != sha256(target_exe))
        servers.append({
            "id": sid,
            "name": data.get("name", sid),
            "running": running,
            "pid": pid,
            "dedicated_version": dedicated_release(spath) or ("0.10+" if supports_010(spath) else "Legacy (pre-0.10)"),
            "update_available": update_available
        })

    return render_template("index.html", servers=servers)


# ============================================================
# ADD SERVER
# ============================================================

@app.route("/server/<server_id>/clone")
@serialized
def clone_server(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    source_path = server_path(server_id)
    source_config = server_config_path(server_id)
    if not os.path.isdir(source_path) or not os.path.exists(source_config):
        return "Source server not found", 404

    i = 1
    while os.path.exists(server_path(f"server_{i}")):
        i += 1
    new_id = f"server_{i}"
    destination = server_path(new_id)
    ports = allocate_ports()
    shutil.copytree(source_path, destination, ignore=shutil.ignore_patterns("result", "results", "logs", "log_history", "serverConfig"))

    data = load_server(server_id)
    data["id"] = new_id
    data["name"] = f"{data.get('name', server_id)} (Copy)"
    data.update(ports)
    result_path = os.path.abspath(os.path.join(destination, "result"))
    os.makedirs(result_path, exist_ok=True)
    data["results_path"] = result_path + "\\"
    data["log_file_path"] = default_log_file_path(new_id)
    data["custom_command"] = ""
    data["remote_entry_list_last_download"] = ""
    data["remote_entry_list_last_error"] = ""
    save_server(new_id, data)

    for entry in os.listdir(result_path):
        entry_path = os.path.join(result_path, entry)
        if os.path.isfile(entry_path) or os.path.islink(entry_path):
            os.remove(entry_path)
        elif os.path.isdir(entry_path):
            shutil.rmtree(entry_path)

    return redirect(url("/dash"))

@app.route("/add")
@serialized
def add():
    if not session.get("ok"):
        return redirect(url("/"))

    i = 1
    while True:
        server_id = f"server_{i}"
        dst = server_path(server_id)

        if not os.path.exists(dst):
            break

        i += 1

    src = app.config["CFG"]["evo_path"]

    if not os.path.isdir(src):
        return "EVO Dedicated Server path not valid"

    ports = allocate_ports()
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("server.json", "serverConfig", "result", "results", "logs", "log_history"))

    os.makedirs(os.path.join(dst, "result"), exist_ok=True)

    data = create_default_server(server_id, app.config["CFG"])
    data.update(ports)
    save_server(server_id, data)

    return redirect(url("/dash"))


# ============================================================
# SERVER DETAIL
# ============================================================

@app.route("/server/<server_id>")
def server_detail(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    data = load_server(server_id)
    return render_template("server.html", server=data, result_files=result_json_files(server_id, data))


# ============================================================
# SETTINGS PAGE
# ============================================================

@app.route("/server/<server_id>/settings")
def server_settings(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    data = load_server(server_id)
    base = server_path(server_id)

    cars_data = load_json_file(os.path.join(base, "cars.json"), {"cars": []})
    practice_events = load_json_file(os.path.join(base, "events_practice.json"), {"events": []})
    race_events = load_json_file(os.path.join(base, "events_race_weekend.json"), {"events": []})
    freeroam_events = load_json_file(os.path.join(base, "events_freeroam.json"), {"events": []})
    # Keep the original stored event intact until explicitly saved, but present
    # a valid equivalent when an older configuration paired practice and race.
    event = selected_event(base, data)
    if event:
        data["event_name"] = event["event_name"]
        data["track_length"] = event["track_length"]
    cars_data = merged_catalog(cars_data, {}, data.get("cars", []))

    selected_car_names = {
        c.get("car_name")
        for c in data.get("cars", [])
    }

    selected_car_map = {
        c.get("car_name"): c
        for c in data.get("cars", [])
    }

    return render_template(
        "settings.html",
        server=data,
        cars=cars_data.get("cars", []),
        practice_events=practice_events.get("events", []),
        race_events=race_events.get("events", []),
        freeroam_events=freeroam_events.get("events", []),
        random_spawn=supports_random_spawn(base),
        modern=supports_010(base),
        assist_keys=ASSIST_KEYS,
        mod_files=sorted(p.name for p in mods_folder().glob("*.kspkg")),
        mod_directory=str(mods_folder()),
        selected_car_names=selected_car_names,
        selected_car_map=selected_car_map,
        default_log_file_path=default_log_file_path(server_id)
    )


@app.route("/server/<server_id>/settings/save", methods=["POST"])
@serialized
def save_settings(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    data = load_server(server_id)

    data["name"] = request.form.get("name", data.get("name", "Server"))
    data["tcp_port"] = int(request.form.get("tcp_port", data.get("tcp_port", 9700)))
    data["udp_port"] = int(request.form.get("udp_port", data.get("udp_port", 9700)))
    data["http_port"] = int(request.form.get("http_port", data.get("http_port", 8080)))
    data["max_players"] = int(request.form.get("max_players", data.get("max_players", 8)))

    data["cycle"] = request.form.get("cycle") == "on"
    data["export_json"] = request.form.get("export_json") == "on"
    data["local_server"] = request.form.get("local_server") == "on" if supports_010(server_path(server_id)) else data.get("local_server", False)
    data["netcode_update_interval"] = int(request.form.get("netcode_update_interval", data.get("netcode_update_interval", 55)))

    data["driver_password"] = request.form.get("driver_password", "")
    data["spectator_password"] = request.form.get("spectator_password", "")
    data["admin_password"] = request.form.get("admin_password", "")

    data["pi_min"] = float(request.form.get("pi_min", data.get("pi_min", 0)) or 0)
    data["pi_max"] = float(request.form.get("pi_max", data.get("pi_max", 0)) or 0)
    data["entry_list_server_url"] = request.form.get("entry_list_server_url", "").strip()
    data["results_post_url"] = request.form.get("results_post_url", "").strip()
    data["token"] = request.form.get("token", "").strip()
    data["entry_list_path"] = request.form.get("entry_list_path", "")
    data["results_path"] = request.form.get("results_path", data.get("results_path", ""))
    data["log_file_path"] = request.form.get("log_file_path", "").strip()
    data["extra_arguments"] = request.form.get("extra_arguments", "").strip()
    data["tuning_type"] = request.form.get("tuning_type", data.get("tuning_type", "TuningAllowed"))
    data["custom_command"] = request.form.get("custom_command", "").strip()

    data["type"] = request.form.get("type", "MultiplayerServerListSessionType_RANKED")
    data["game_type"] = request.form.get("game_type", "GameModeType_PRACTICE")
    data["weather"] = request.form.get("weather", "GameModeSelectionWeatherType_CLEAR")
    data["weather_behavior"] = request.form.get("weather_behavior", "GameModeSelectionWeatherBehaviour_STATIC")
    data["initial_grip"] = request.form.get("initial_grip", "InitialGrip_GREEN")

    track_value = request.form.get("track_value", "")
    if track_value:
        parts = track_value.split("|")
        if len(parts) == 4:
            data["track"] = parts[0]
            data["layout"] = parts[1]
            data["event_name"] = parts[2]
            data["track_length"] = int(parts[3])

    # Practice settings
    data["practice_length"] = int(request.form.get("practice_length", data.get("practice_length", 300)))
    data["practice_hour"] = int(request.form.get("practice_hour", data.get("practice_hour", 16)))
    data["practice_minute"] = int(request.form.get("practice_minute", data.get("practice_minute", 0)))
    data["practice_time_multiplier"] = int(request.form.get("practice_time_multiplier", data.get("practice_time_multiplier", data.get("time_multiplier", 1))))
    data["practice_max_wait_to_box"] = int(request.form.get("practice_max_wait_to_box", data.get("practice_max_wait_to_box", data.get("max_wait_to_box", 10))))
    data["practice_overtime"] = int(request.form.get("practice_overtime", data.get("practice_overtime", data.get("overtime", 10))))

    # Race Weekend settings
    for prefix in ("qualify", "warmup", "race"):
        data[f"{prefix}_length"] = int(request.form.get(f"{prefix}_length", data.get(f"{prefix}_length", 300)))
        data[f"{prefix}_hour"] = int(request.form.get(f"{prefix}_hour", data.get(f"{prefix}_hour", 16)))
        data[f"{prefix}_minute"] = int(request.form.get(f"{prefix}_minute", data.get(f"{prefix}_minute", 0)))
        data[f"{prefix}_time_multiplier"] = int(request.form.get(f"{prefix}_time_multiplier", data.get(f"{prefix}_time_multiplier", 1)))
        data[f"{prefix}_max_wait_to_box"] = int(request.form.get(f"{prefix}_max_wait_to_box", data.get(f"{prefix}_max_wait_to_box", 10)))
        data[f"{prefix}_overtime"] = int(request.form.get(f"{prefix}_overtime", data.get(f"{prefix}_overtime", 10)))

    data["race_duration_type"] = request.form.get("race_duration_type", data.get("race_duration_type", "GameModeSelectionDuration_TIME"))
    data["min_waiting_for_players"] = int(request.form.get("min_waiting_for_players", data.get("min_waiting_for_players", 10)))
    data["max_waiting_for_players"] = int(request.form.get("max_waiting_for_players", data.get("max_waiting_for_players", 30)))
    mandatory_pitstop_allowed = (
        data["race_duration_type"] == "GameModeSelectionDuration_TIME"
        and data["race_length"] > 1200
    )
    data["mandatory_pitstop"] = mandatory_pitstop_allowed and request.form.get("mandatory_pitstop") == "on"
    data["mandatory_pitstop_refuel"] = data["mandatory_pitstop"] and request.form.get("mandatory_pitstop_refuel") == "on"
    data["mandatory_pitstop_tyre_change"] = data["mandatory_pitstop"] and request.form.get("mandatory_pitstop_tyre_change") == "on"
    data["pit_window_time"] = int(request.form.get("pit_window_time", data.get("pit_window_time", 600)) or 600)
    if supports_010(server_path(server_id)):
        data["race_start_mode"] = request.form.get("race_start_mode", "Standing_Grid")
        for key in ASSIST_KEYS:
            data[key] = request.form.get(key, "RacingSetting_OFF" if key == "automatic_drs" else FREE)
        data["stability_control_bypass"] = request.form.get("stability_control_bypass") == "on"
        data["stability_control"] = float(request.form.get("stability_control", 0))
        data["damage_rate"] = float(request.form.get("damage_rate", 100))
        data["freeroam_hour"] = int(request.form.get("freeroam_hour", 16))
        data["freeroam_minute"] = int(request.form.get("freeroam_minute", 0))
        data["freeroam_time_multiplier"] = int(request.form.get("freeroam_time_multiplier", 1))
        data["freeroam_spawn_park"] = int(request.form.get("freeroam_spawn_park", 0))
        data["freeroam_traffic_mode"] = request.form.get("freeroam_traffic_mode", "FreeRoamTrafficMode_Standard")
        data["freeroam_traffic_quantity"] = request.form.get("freeroam_traffic_quantity", "FreeRoamTrafficQuantity_Medium")
        data["freeroam_enable_traffic_collisions"] = request.form.get("freeroam_enable_traffic_collisions") == "on"

    selected_cars = request.form.getlist("selected_cars")
    cars = []

    for car_name in selected_cars:
        ballast = int(float(request.form.get(f"ballast_{car_name}", 0) or 0))
        restrictor = int(float(request.form.get(f"restrictor_{car_name}", 0) or 0))

        cars.append({
            "car_name": car_name,
            "ballast": ballast,
            "restrictor": restrictor
        })

    data["cars"] = cars

    try:
        data = validate_server(server_id, data)
        save_server(server_id, data)
    except (ValueError, OSError) as exc:
        flash(str(exc), "error")
        return redirect(url(f"/server/{server_id}/settings"))

    return redirect(url(f"/server/{server_id}/settings"))


@app.route("/server/<server_id>/entrylist/download", methods=["POST"])
def download_remote_entrylist(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    data = load_server(server_id)
    remote_url = request.form.get("entry_list_server_url", data.get("entry_list_server_url", "")).strip()
    token = request.form.get("token", data.get("token", "")).strip()

    data["entry_list_server_url"] = remote_url
    data["results_post_url"] = request.form.get("results_post_url", data.get("results_post_url", "")).strip()
    data["token"] = token

    if not remote_url:
        data["remote_entry_list_last_error"] = "Entry List Server URL is empty"
        save_server(server_id, data)
        return redirect(url(f"/server/{server_id}/settings?remote_status=missing_url"))

    try:
        parsed_url = urllib.parse.urlparse(remote_url)
        if parsed_url.scheme not in {"http", "https"}:
            raise ValueError("Only http:// and https:// URLs are supported")

        req = urllib.request.Request(
            remote_url,
            headers={
                "Accept": "application/json",
                "User-Agent": "EVO-Web-Server-Manager"
            }
        )
        if token:
            req.add_header("Authorization", f"Bearer {token}")

        with urllib.request.urlopen(req, timeout=20) as response:
            raw = response.read(10 * 1024 * 1024)

        parsed = json.loads(raw.decode("utf-8-sig"))
        entry_path = os.path.abspath(os.path.join(server_path(server_id), "remote_entry_list.json"))

        with open(entry_path, "w", encoding="utf-8") as f:
            json.dump(parsed, f, indent=2, ensure_ascii=False)

        data["entry_list_path"] = entry_path
        data["remote_entry_list_path"] = entry_path
        data["remote_entry_list_last_download"] = time.strftime("%Y-%m-%d %H:%M:%S")
        data["remote_entry_list_last_error"] = ""
        save_server(server_id, data)

        return redirect(url(f"/server/{server_id}/settings?remote_status=downloaded"))
    except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
        data["remote_entry_list_last_error"] = str(exc)
        save_server(server_id, data)
        return redirect(url(f"/server/{server_id}/settings?remote_status=error"))


@app.route("/server/<server_id>/results/<filename>")
def download_result_json(server_id, filename):
    if not session.get("ok"):
        return redirect(url("/"))

    data = load_server(server_id)
    path = safe_result_json_path(server_id, filename)
    return send_file(path, as_attachment=True, download_name=os.path.basename(path))




def build_generated_command(server_id, data):
    data = validate_server(server_id, data)
    serverconfig = encode_evo_payload(build_serverconfig(data))
    modern = supports_010(server_path(server_id))
    seasondefinition = encode_evo_payload(build_seasondefinition(data, modern))
    exe = server_exe_path(server_id)

    parts = [
        f'"{exe}"',
        "-serverconfig",
        serverconfig,
        "-seasondefinition",
        seasondefinition,
    ]

    log_file_path = effective_log_file_path(server_id, data)
    if log_file_path:
        log_dir = os.path.dirname(log_file_path)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        parts.extend(["-log_file", quote_command_arg(log_file_path)])

    extra_arguments = (data.get("extra_arguments") or "").strip()
    if data.get("local_server") and modern and "-no_lobby" not in extra_arguments.split():
        parts.append("-no_lobby")
    if extra_arguments:
        parts.append(extra_arguments)

    return " ".join(parts)


def build_start_command(server_id, data):
    """Return the command line used to start the server.

    If custom_command is filled, it is used as an override.
    The user may paste either:
    - only Kunos arguments: -serverconfig ... -seasondefinition ...
    - a full command including AssettoCorsaEVOServer.exe
    """
    manual = (data.get("custom_command") or "").strip()
    if manual:
        if manual.startswith("-"):
            return f'"{server_exe_path(server_id)}" {manual}'
        return manual

    return build_generated_command(server_id, data)

# ============================================================
# COMMAND
# ============================================================

@app.route("/server/<server_id>/command")
def server_command(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    data = load_server(server_id)

    try:
        generated = build_generated_command(server_id, data)
    except (ValueError, OSError) as exc:
        flash(str(exc), "error")
        return redirect(url(f"/server/{server_id}/settings"))
    active = build_start_command(server_id, data)

    if (data.get("custom_command") or "").strip():
        return (
            "<h3>Active command: custom Kunos command override</h3>"
            f"<pre>{active}</pre>"
            "<h3>Generated command from manager</h3>"
            f"<pre>{generated}</pre>"
        )

    return f"<pre>{generated}</pre>"


# ============================================================
# START / STOP
# ============================================================

@app.route("/server/<server_id>/start")
@serialized
def start_server(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    pids = load_pids()
    old_pid = pids.get(server_id)

    if old_pid and is_pid_running(old_pid):
        if request.args.get("next") == "dash":
            return redirect(url("/dash"))
        return redirect(url(f"/server/{server_id}"))

    data = load_server(server_id)
    try:
        start_server_process(server_id, data)
    except (ValueError, OSError) as exc:
        flash(str(exc), "error")
        return redirect(url("/dash"))

    if request.args.get("next") == "dash":
        return redirect(url("/dash"))

    return redirect(url(f"/server/{server_id}"))


@app.route("/server/<server_id>/stop")
@serialized
def stop_server(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    pids = load_pids()
    pid = pids.get(server_id)

    if pid and is_pid_running(pid):
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/F"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW
            )
        except Exception:
            pass

    if pid and is_pid_running(pid):
        flash("Server could not be stopped", "error")
        return redirect(url("/dash"))
    pids.pop(server_id, None)
    save_pids(pids)

    if request.args.get("next") == "dash":
        return redirect(url("/dash"))

    return redirect(url(f"/server/{server_id}"))


@app.route("/server/<server_id>/delete")
def delete_server_confirm(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    data = load_server(server_id)
    return (
        f"<h2>Delete server: {data.get('name', server_id)}</h2>"
        "<p>Choose what you want to delete.</p>"
        f"<p><a href='{url(f'/server/{server_id}/delete/do?mode=config')}'>Delete configuration only</a></p>"
        f"<p><a href='{url(f'/server/{server_id}/delete/do?mode=folder')}'>Delete entire server folder</a></p>"
        f"<p><a href='{url('/dash')}'>Cancel</a></p>"
    )


@app.route("/server/<server_id>/delete/do")
def delete_server_do(server_id):
    if not session.get("ok"):
        return redirect(url("/"))

    mode = request.args.get("mode", "config")

    # Stop it first if needed.
    pids = load_pids()
    pid = pids.get(server_id)
    if pid:
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/F"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW
            )
        except Exception:
            pass
        pids.pop(server_id, None)
        save_pids(pids)

    if mode == "folder":
        shutil.rmtree(server_path(server_id), ignore_errors=True)
    else:
        try:
            os.remove(server_config_path(server_id))
        except FileNotFoundError:
            pass

    return redirect(url("/dash"))


@app.route("/sync_servers")
@serialized
def sync_servers():
    if not session.get("ok"):
        return redirect(url("/"))

    src = app.config["CFG"].get("evo_path", "")
    if not os.path.isdir(src):
        return "Main EVO Dedicated Server folder is not valid"

    pids = load_pids()
    try:
        paths, unknown = running_dedicated_paths()
    except (OSError, subprocess.SubprocessError) as exc:
        flash(f"Unable to verify running dedicated processes: {exc}", "error")
        return redirect(url("/dash"))
    for dst in server_dirs(SERVERS_DIR):
        if unknown or is_pid_running(pids.get(dst.name)) or os.path.normcase(str((dst/"AssettoCorsaEVOServer.exe").resolve())) in paths:
            flash(f"{dst.name}: running, skipped. Stop it before updating.", "error")
            continue
        try:
            backup = sync_content(src, dst)
            flash(f"{dst.name}: files synchronized. Custom cars preserved. Backup: {backup.name}", "success")
        except (ValueError, OSError, KeyError) as exc:
            flash(f"{dst.name}: update failed: {exc}", "error")
    return redirect(url("/dash"))

@app.route("/server/<server_id>/mods/import", methods=["POST"])
@serialized
def import_mod(server_id):
    if not session.get("ok"):
        return redirect(url("/"))
    if not re.fullmatch(r"server_\d+", server_id) or not os.path.isfile(server_config_path(server_id)):
        abort(404)
    try:
        if is_pid_running(load_pids().get(server_id)):
            raise ValueError("Stop this server before registering a mod.")
        presets = register_installed_mod(request.form.get("mod_package", ""),
                                         server_path(server_id), app.config["CFG"]["evo_path"])
        flash("Imported: " + ", ".join(presets) + ". Select the cars and save settings.", "success")
    except (ValueError, OSError, KeyError) as exc:
        flash(str(exc), "error")
    return redirect(url(f"/server/{server_id}/settings"))


@app.route("/start_all")
@serialized
def start_all_servers():
    if not session.get("ok"):
        return redirect(url("/"))

    pids = load_pids()

    for folder in server_dirs(SERVERS_DIR):
        sid = folder.name
        if os.path.isdir(server_path(sid)) and os.path.exists(server_config_path(sid)):
            old_pid = pids.get(sid)

            if old_pid and is_pid_running(old_pid):
                continue

            data = load_server(sid)
            try:
                start_server_process(sid, data)
            except (OSError, ValueError) as exc:
                flash(f"{sid}: {exc}", "error")

    # start_server_process already saves the updated PID list.

    return redirect(url("/dash"))


@app.route("/stop_all")
@serialized
def stop_all_servers():
    if not session.get("ok"):
        return redirect(url("/"))

    pids = load_pids()

    for sid, pid in list(pids.items()):
        if not is_pid_running(pid):
            pids.pop(sid, None)
            continue
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/F"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW
            )
        except Exception:
            pass

        if not is_pid_running(pid):
            pids.pop(sid, None)
        else:
            flash(f"{sid}: unable to stop", "error")
    save_pids(pids)

    return redirect(url("/dash"))
