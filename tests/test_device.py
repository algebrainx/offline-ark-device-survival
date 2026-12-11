import json, os, sys, tempfile, threading, unittest, urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from ark_device import ask, battery, power, runtime, serve
from ark_device.__main__ import main

PAGE = "---\ntitle: Wasser\n---\n## Abkochen\nWasser mindestens drei Minuten sprudelnd kochen, dann abkühlen lassen.\n\n## Vorrat\nPro Person und Tag etwa zwei Liter Trinkwasser lagern.\n"
PAGE2 = "---\ntitle: Feuer\n---\n## Funken\nZunder und trockenes Holz bereitlegen.\n"


def make_ark(root):
    os.makedirs(os.path.join(root, "content"))
    open(os.path.join(root, "index.html"), "w").write("<h1>ark</h1>")
    open(os.path.join(root, "content", "wasser.md"), "w", encoding="utf-8").write(PAGE)
    open(os.path.join(root, "content", "feuer.md"), "w", encoding="utf-8").write(PAGE2)
    open(os.path.join(root, "content", "_quellen.md"), "w", encoding="utf-8").write("## x\nWasser")


class RuntimeT(unittest.TestCase):
    def test_battery_only(self):
        e = runtime.estimate(37, 2.0)  # 10 Ah * 3.7 V
        self.assertEqual(e["hours_on_battery"], 14.8)
        self.assertFalse(e["sustainable"])

    def test_solar_sustainable(self):
        e = runtime.estimate(37, 2.0, panel_w=20, sun_hours=5)
        self.assertTrue(e["sustainable"])
        self.assertIsNone(e["autonomy_days"])

    def test_validation(self):
        with self.assertRaises(ValueError):
            runtime.estimate(0, 1)
        with self.assertRaises(ValueError):
            runtime.estimate(10, 1, usable=0)


class PowerT(unittest.TestCase):
    def test_modes(self):
        self.assertEqual(decide(80), "normal")
        self.assertEqual(decide(35), "saver")
        self.assertEqual(decide(15), "critical")
        self.assertEqual(decide(5), "shutdown")

    def test_charging_prevents_shutdown(self):
        self.assertEqual(power.decide(5, charging=True), "critical")

    def test_invalid(self):
        with self.assertRaises(ValueError):
            power.decide(120)

    def test_sysfs(self):
        with tempfile.TemporaryDirectory() as t:
            d = os.path.join(t, "BAT0")
            os.makedirs(d)
            for n, v in (("type", "Battery"), ("capacity", "42"), ("status", "Discharging")):
                open(os.path.join(d, n), "w").write(v + "\n")
            self.assertEqual(power.read_sysfs(t), (42, False))
            self.assertIsNone(power.read_sysfs(os.path.join(t, "none")))

    def test_run_writes_state_and_acts(self):
        with tempfile.TemporaryDirectory() as t:
            st = os.path.join(t, "s", "state.json")
            out = power.run(None, lambda: (6, False), st, once=True, dry_run=True, actions={"shutdown": "echo bye"})
            self.assertEqual(out, "shutdown")
            self.assertEqual(json.load(open(st))["mode"], "shutdown")


class BatteryT(unittest.TestCase):
    def test_curve_points_and_clamp(self):
        self.assertEqual(battery.lipo_percent(4.2), 100)
        self.assertEqual(battery.lipo_percent(4.5), 100)
        self.assertEqual(battery.lipo_percent(3.0), 0)
        self.assertEqual(battery.lipo_percent(3.7), 35)

    def test_monotonic(self):
        vals = [battery.lipo_percent(3.2 + i * 0.01) for i in range(100)]
        self.assertEqual(vals, sorted(vals))

    def test_read_file_voltage(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "s.json")
            json.dump({"voltage": 3.8, "charging": True}, open(p, "w"))
            self.assertEqual(power.read_file(p), (55, True))
            json.dump({"percent": 12}, open(p, "w"))
            self.assertEqual(power.read_file(p), (12, False))


def decide(p):
    return power.decide(p)


class AskT(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        make_ark(self.t)
        self.idx = ask.Index(ask.load_sections(os.path.join(self.t, "content")))

    def test_sections_skip_underscore_files(self):
        self.assertEqual({s["file"] for s in self.idx.sections}, {"wasser.md", "feuer.md"})

    def test_finds_right_section(self):
        r = self.idx.search("Wasser abkochen")
        self.assertEqual(r[0]["heading"], "Abkochen")
        self.assertEqual(r[0]["page"], "Wasser")

    def test_no_match(self):
        self.assertEqual(self.idx.search("xyzzy"), [])

    def test_cli(self):
        rc = main(["ask", "--ark", self.t, "Zunder"])
        self.assertEqual(rc, 0)
        self.assertEqual(main(["ask", "--ark", os.path.join(self.t, "nope"), "x"]), 2)


class StatusT(unittest.TestCase):
    def test_read_state_and_stale(self):
        t = tempfile.mkdtemp()
        st = os.path.join(t, "s.json")
        self.assertIsNone(power.read_state(st))
        power.write_state(st, 55, True, "normal")
        now = json.load(open(st))["time"]
        d = power.read_state(st, now=now + 10)
        self.assertEqual((d["percent"], d["age"], d["stale"]), (55, 10, False))
        self.assertTrue(power.read_state(st, now=now + 500)["stale"])
        open(st, "w").write("not json")
        self.assertIsNone(power.read_state(st))

    def test_status_cli(self):
        t = tempfile.mkdtemp()
        st = os.path.join(t, "s.json")
        self.assertEqual(main(["status", "--state", st]), 3)
        power.write_state(st, 30, False, "saver")
        self.assertEqual(main(["status", "--state", st]), 0)
        self.assertEqual(main(["status", "--state", st, "--json"]), 0)
        self.assertEqual(main(["status", "--state", st, "--max-age", "-1"]), 4)


class ServeT(unittest.TestCase):
    def test_endpoints(self):
        t = tempfile.mkdtemp()
        make_ark(t)
        st = os.path.join(t, "state.json")
        power.write_state(st, 55, True, "normal")
        idx = ask.Index(ask.load_sections(os.path.join(t, "content")))
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), serve.make_handler(t, st, idx))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d" % httpd.server_address[1]
        try:
            self.assertIn(b"ark", urllib.request.urlopen(base + "/index.html").read())
            self.assertEqual(json.load(urllib.request.urlopen(base + "/device/status.json"))["percent"], 55)
            r = json.load(urllib.request.urlopen(base + "/device/ask?q=Zunder"))
            self.assertEqual(r["results"][0]["heading"], "Funken")
        finally:
            httpd.shutdown()


if __name__ == "__main__":
    unittest.main()
