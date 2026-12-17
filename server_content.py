"""Non-destructive dedicated server content updates and migration."""
import hashlib
import mmap
from functools import lru_cache
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

EVENT_FILES = {"GameModeType_PRACTICE": "events_practice.json",
               "GameModeType_RACE_WEEKEND": "events_race_weekend.json",
               "GameModeType_FREEROAM": "events_freeroam.json"}
OFFICIAL_FILES = {"AssettoCorsaEVOServer.exe", "content.kspkg", "cars.json",
                  "ServerLauncher.exe", "ServerLauncher.dll", "ServerLauncher.deps.json",
                  "ServerLauncher.runtimeconfig.json", "evo.ico", "steam_appid.txt",
                  "libcrypto-3-x64.dll", "libssl-3-x64.dll", "OptickCore.dll",
                  "WinPixEventRuntime.dll", "steam_api64.dll", "steamclient.dll",
                  "steamclient64.dll", "steamwebrtc.dll", "steamwebrtc64.dll",
                  "tier0_s.dll", "tier0_s64.dll", "vstdlib_s.dll", "vstdlib_s64.dll",
                  *EVENT_FILES.values()}

def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def write_json(path, data):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".evo-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(data, out, indent=2, ensure_ascii=False)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def server_dirs(root):
    root = Path(root)
    return sorted((p for p in root.glob("server_*") if p.is_dir() and
                   re.fullmatch(r"server_\d+", p.name) and (p / "server.json").is_file()),
                  key=lambda p: int(p.name.split("_")[1]))

def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def supports_010(folder):
    return (Path(folder) / "events_freeroam.json").is_file()

@lru_cache(maxsize=128)
def _release(path, mtime_ns, size):
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as binary:
        match = re.search(rb"(?<![\d.])(\d+\.\d+\.\d+)\+release\.\d+", binary)
        return match[1].decode("ascii") if match else None

def dedicated_release(folder):
    path = Path(folder) / "AssettoCorsaEVOServer.exe"
    try:
        stat = path.stat()
        return _release(path, stat.st_mtime_ns, stat.st_size)
    except (OSError, ValueError):
        return None

def supports_random_spawn(folder):
    version = dedicated_release(folder)
    return bool(version and tuple(map(int, version.split("."))) >= (0, 10, 2) and supports_010(folder))

def merged_catalog(official, existing, selected=()):
    result = dict(official)
    rows = {row["name"]: dict(row) for row in official["cars"]}
    for row in existing.get("cars", []):
        if row["name"] not in rows:
            rows[row["name"]] = dict(row)
    # Preserve even an already selected preset missing from an older catalogue.
    for row in selected:
        name = row["car_name"]
        rows.setdefault(name, {"name": name, "display_name": name + " (custom preset)",
                               "performance_indicator": 0, "property_1": 1,
                               "property_2": 0, "property_3": 0})
    result["cars"] = sorted(rows.values(), key=lambda c: c["display_name"].casefold())
    return result

def sync_content(source, destination):
    """Stage all changed official files before touching a stopped server.
    Keep a rollback folder outside servers/ and never replace user files.
    Caller must ensure no process is using this destination."""
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or not (source / "AssettoCorsaEVOServer.exe").is_file():
        raise ValueError("Invalid dedicated server source folder")
    for required in ("content.kspkg", "cars.json", "events_practice.json", "events_race_weekend.json"):
        if not (source / required).is_file():
            raise ValueError(f"Missing official file: {required}")
    config = read_json(destination / "server.json")
    catalog = merged_catalog(read_json(source / "cars.json"),
                             read_json(destination / "cars.json") if (destination / "cars.json").exists() else {},
                             config.get("cars", []))
    backup_root = destination.parent.parent / "dedicated_backups"
    backup_root.mkdir(exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix=destination.name + "-", dir=backup_root))
    changed = []
    staged = backup / "staged"
    staged.mkdir()
    for name in sorted(OFFICIAL_FILES):
        src, dst = source / name, destination / name
        if not src.is_file():
            continue
        if name == "cars.json":
            write_json(staged / name, catalog)
        else:
            if dst.is_file() and sha256(src) == sha256(dst):
                continue
            shutil.copy2(src, staged / name)
            if sha256(src) != sha256(staged / name):
                raise OSError(f"Copy verification failed: {name}")
        if dst.exists():
            shutil.copy2(dst, backup / name)
        changed.append(name)
    applied = []
    try:
        for name in changed:
            os.replace(staged / name, destination / name)
            applied.append(name)
    except Exception:
        for name in reversed(applied):
            if (backup / name).exists():
                shutil.copy2(backup / name, destination / name)
            else:
                (destination / name).unlink()
        raise
    staged.rmdir()
    return backup

def selected_event(folder, data):
    path = Path(folder) / EVENT_FILES.get(data.get("game_type"), "events_practice.json")
    if not path.is_file():
        return None
    events = read_json(path)["events"]
    matches = [e for e in events if e["track"] == data.get("track") and e["layout"] == data.get("layout")]
    return next((e for e in matches if e["event_name"] == data.get("event_name")), matches[0] if len(matches)==1 else None)

def migrate_installation(source, target):
    """Copy a stopped installation; never overwrite an existing target install.
    Per-user Saved Games packages stay in place (same computer/account)."""
    source, target = Path(source).resolve(), Path(target).resolve()
    data = read_json(source / "app_config.json")
    if not isinstance(data, dict):
        raise ValueError("Invalid app_config.json")
    if source == target:
        return data
    if source in target.parents or target in source.parents:
        raise ValueError("Select two separate installation folders")
    if any((target / name).exists() for name in ("app_config.json", "servers", "running_servers.json")):
        raise ValueError("Destination already contains settings or servers; use its existing installation instead.")
    if not (source / "servers").is_dir():
        raise ValueError("Previous servers folder not found")
    stage = Path(tempfile.mkdtemp(prefix=".migration-", dir=target))
    def remap(value):
        if isinstance(value, str) and value and os.path.isabs(value):
            try:
                relative = Path(value).resolve().relative_to(source)
                return str(target / relative) + ("\\" if value.endswith(("\\", "/")) else "")
            except ValueError:
                pass
        return value
    try:
        shutil.copytree(source / "servers", stage / "servers")
        for folder in server_dirs(stage / "servers"):
            cfg = read_json(folder / "server.json")
            for key in ("results_path", "log_file_path", "entry_list_path", "remote_entry_list_path", "launch_path"):
                if key in cfg:
                    cfg[key] = remap(cfg[key])
            # Manual commands can contain old absolute paths or encoded data.
            # Preserve them for review; do not silently rewrite opaque commands.
            write_json(folder / "server.json", cfg)
        for key in ("evo_path",):
            if key in data:
                data[key] = remap(data[key])
        wanted = {}
        old_pids = source / "running_servers.json"
        if old_pids.is_file():
            wanted = {p.name: 0 for p in server_dirs(stage / "servers") if p.name in read_json(old_pids)}
        write_json(stage / "running_servers.json", wanted)
        write_json(stage / "app_config.json", data)
        for name in ("servers", "running_servers.json", "app_config.json"):
            if (target / name).exists():
                raise ValueError(f"Destination already contains {name}")
        moved = []
        try:
            for name in ("servers", "running_servers.json", "app_config.json"):
                os.rename(stage / name, target / name)
                moved.append(name)
        except Exception:
            for name in reversed(moved):
                os.rename(target / name, stage / name)
            raise
    finally:
        # Keep staging data for recovery if any step failed.
        if not any(stage.iterdir()):
            stage.rmdir()
    return data
