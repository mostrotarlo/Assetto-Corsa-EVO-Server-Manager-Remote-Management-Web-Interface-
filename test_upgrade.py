import base64
import json
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

import web_server as web
from evo_mapper import build_seasondefinition
from server_content import migrate_installation, sync_content, write_json, read_json

class UpgradeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "official"
        self.source.mkdir()
        self.old = self.root / "old"
        self.old.mkdir()
        self.servers = self.old / "servers"
        self.servers.mkdir()
        self.s = self.servers / "server_1"
        self.s.mkdir()
        self.mod = {"name":"custom", "display_name":"My mod", "performance_indicator":0,
                    "property_1":1, "property_2":0, "property_3":0}
        self.car = {**self.mod, "name":"official", "display_name":"Official car", "performance_indicator":10}
        events = [{"track":"Imola","layout":"GP","event_name":"GP Time Attack","track_length":4909,
                   "max_pit_slot":29,"spawns":[],"is_rolling_start_allowed":False}]
        race = [dict(events[0], event_name="GP Race", is_rolling_start_allowed=True)]
        free = [{"track":"Eifel","layout":"Freeroam","event_name":"Freeroam","track_length":0,
                 "max_pit_slot":24,"spawns":[{"name":"Adenau","max_pit_slot":12}], "is_rolling_start_allowed":False}]
        for folder in (self.source, self.s):
            (folder / "AssettoCorsaEVOServer.exe").write_bytes(b"new" if folder == self.source else b"old")
            (folder / "content.kspkg").write_bytes(b"official content")
            write_json(folder/"events_practice.json", {"events":events})
            write_json(folder/"events_race_weekend.json", {"events":race})
        write_json(self.source/"events_freeroam.json", {"events":free})
        write_json(self.source/"cars.json", {"cars":[self.car]})
        write_json(self.s/"cars.json", {"cars":[dict(self.car, performance_indicator=8), self.mod]})
        (self.s/"result").mkdir()
        (self.s/"result"/"history.json").write_text("history")
        (self.s/"serverConfig").mkdir()
        (self.s/"serverConfig"/"log.txt").write_text("log")
        (self.s/"custom.kspkg").write_bytes(b"mod")
        self.cfg = dict({
            "id":"server_1","name":"Test","tcp_port":29700,"udp_port":29700,"http_port":28080,
            "game_type":"GameModeType_RACE_WEEKEND","track":"Imola","layout":"GP",
            "event_name":"GP Time Attack","track_length":4909,"max_players":8,
            "cars":[{"car_name":"custom","ballast":12,"restrictor":3}],
            "results_path":str(self.s/"result"),"log_file_path":str(self.s/"serverConfig"/"log.txt"),
            "export_json":True})
        write_json(self.s/"server.json", self.cfg)
        write_json(self.old/"app_config.json", {"evo_path":str(self.source),"password":"test","host":"127.0.0.1"})
        write_json(self.old/"running_servers.json", {"server_1":1234})
        self.patch = patch.multiple(web, SERVERS_DIR=str(self.servers), PIDS_FILE=str(self.old/"running_servers.json"))
        self.patch.start()
        web.app.config.update(TESTING=True, CFG={"evo_path":str(self.source),"password":"test"})

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_sync_preserves_data(self):
        before = (self.s/"server.json").read_bytes()
        backup = sync_content(self.source, self.s)
        self.assertEqual((self.s/"AssettoCorsaEVOServer.exe").read_bytes(), b"new")
        self.assertEqual((backup/"AssettoCorsaEVOServer.exe").read_bytes(), b"old")
        self.assertEqual((self.s/"server.json").read_bytes(),before)
        self.assertEqual((self.s/"custom.kspkg").read_bytes(),b"mod")
        self.assertEqual((self.s/"result"/"history.json").read_text(),"history")
        self.assertEqual((self.s/"serverConfig"/"log.txt").read_text(),"log")
        cars = {c["name"]:c for c in read_json(self.s/"cars.json")["cars"]}
        self.assertEqual(cars["official"]["performance_indicator"],10)
        self.assertEqual(cars["custom"],self.mod)
        sync_content(self.source,self.s)
        self.assertEqual(len(read_json(self.s/"cars.json")["cars"]),2)

    def test_migration(self):
        target=self.root/"new"
        target.mkdir()
        migrate_installation(self.old,target)
        cfg=read_json(target/"servers"/"server_1"/"server.json")
        self.assertEqual(cfg["cars"],self.cfg["cars"])
        self.assertEqual(cfg["log_file_path"],str(target/"servers"/"server_1"/"serverConfig"/"log.txt"))
        self.assertEqual(read_json(target/"running_servers.json"),{"server_1":0})
        self.assertEqual(read_json(self.s/"server.json"),self.cfg)
        with self.assertRaises(ValueError):
            migrate_installation(self.old,target)

    def test_season(self):
        sync_content(self.source,self.s)
        data=web.validate_server("server_1",dict(self.cfg,race_start_mode="RollingStart_Full",race_duration_type="GameModeSelectionDuration_LAPS"))
        self.assertEqual(data["event_name"],"GP Race")
        season=build_seasondefinition(data,True)
        self.assertEqual(season["game_config"]["race_start_mode"],"RollingStart_Full")
        self.assertIn("asssist_preset",season)
        self.assertNotIn("asssist_preset",build_seasondefinition(data,False))
        data.update(game_type="GameModeType_FREEROAM",track="Eifel",layout="Freeroam",event_name="Freeroam",
                    max_players=24,freeroam_spawn_park=0,local_server=True)
        data=web.validate_server("server_1",data)
        season=build_seasondefinition(data,True)
        self.assertNotIn("practice_duration",season["game_config"])
        self.assertEqual(season["game_config"]["freeroam_spawn_park"],0)
        cmd=web.build_generated_command("server_1",data)
        self.assertIn("-no_lobby",cmd)
        token=cmd.split("-seasondefinition ")[1].split()[0]
        decoded=json.loads(zlib.decompress(base64.b64decode(token+"="*(-len(token)%4))[4:]))
        self.assertEqual(decoded,season)
        with self.assertRaises(ValueError):
            web.validate_server("server_1",dict(data,max_players=25))

    def test_random_spawn(self):
        sync_content(self.source, self.s)
        data = dict(self.cfg, game_type="GameModeType_FREEROAM", track="Eifel",
                    layout="Freeroam", event_name="Freeroam", freeroam_spawn_park=-1)
        exe = self.s / "AssettoCorsaEVOServer.exe"
        exe.write_bytes(b"0.10.1+release.112")
        with self.assertRaisesRegex(ValueError, "Random spawn"):
            web.validate_server("server_1", data)
        exe.write_bytes(b"build 0.10.2+release.122")
        self.assertEqual(web.dedicated_release(self.s), "0.10.2")
        write_json(self.s / "server.json", data)
        with web.app.test_client() as c:
            with c.session_transaction() as session:
                session["ok"] = True
            self.assertIn(b'value="-1" selected>Random spawn point', c.get("/server/server_1/settings").data)
        cmd = web.build_generated_command("server_1", data)
        token = cmd.split("-seasondefinition ")[1].split()[0]
        payload = json.loads(zlib.decompress(base64.b64decode(token+"="*(-len(token)%4))[4:]))
        self.assertEqual(payload["game_config"]["freeroam_spawn_park"], -1)
        for invalid in (-2, 1):
            with self.assertRaises(ValueError):
                web.validate_server("server_1", dict(data, freeroam_spawn_park=invalid))

    def test_routes(self):
        sync_content(self.source,self.s)
        (self.servers/".gitkeep").touch()
        with web.app.test_client() as c:
            with c.session_transaction() as session:
                session["ok"]=True
            self.assertEqual(c.get("/dash").status_code,200)
            response=c.get("/server/server_1/settings")
            self.assertEqual(response.status_code,200)
            self.assertIn(b"Free Roam",response.data)
            self.assertIn(b"My mod",response.data)
            with patch.object(web,"is_pid_running",return_value=True), patch.object(web,"running_dedicated_paths",return_value=(set(),False)):
                old=(self.s/"cars.json").read_bytes()
                c.get("/sync_servers")
                self.assertEqual(old,(self.s/"cars.json").read_bytes())

    def test_log_archive(self):
        web.archive_dedicated_log("server_1",self.cfg)
        self.assertEqual([p.read_text() for p in (self.s/"log_history").glob("*.txt")],["log"])

if __name__=="__main__":
    unittest.main()
