import argparse, json, os, sys

from . import __version__, ask, power, runtime, serve

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARK = os.path.join(HERE, "vendor", "offline-ark")


def main(argv=None):
    p = argparse.ArgumentParser(prog="ark-device", description="Run Offline-Ark on a battery/solar powered device.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("ask", help="search the Offline-Ark knowledge pages")
    a.add_argument("query", nargs="+")
    a.add_argument("--ark", default=ARK)
    a.add_argument("--lang", default="de", choices=["de", "en", "es", "ar"])
    a.add_argument("-k", type=int, default=3)
    a.add_argument("--json", action="store_true")

    r = sub.add_parser("runtime", help="battery runtime and solar balance")
    r.add_argument("--battery-wh", type=float, required=True)
    r.add_argument("--load-w", type=float, required=True)
    r.add_argument("--panel-w", type=float, default=0)
    r.add_argument("--sun-hours", type=float, default=0)
    r.add_argument("--duty", type=float, default=1.0)
    r.add_argument("--json", action="store_true")

    s = sub.add_parser("serve", help="serve Offline-Ark on the local network")
    s.add_argument("--ark", default=ARK)
    s.add_argument("--port", type=int, default=8080)
    s.add_argument("--state", default="/run/ark-device/state.json")

    d = sub.add_parser("power", help="battery daemon (writes state, switches modes, safe shutdown)")
    d.add_argument("--source", default="sysfs", help="'sysfs' or a path to a JSON file {percent, charging}")
    d.add_argument("--state", default="/run/ark-device/state.json")
    d.add_argument("--interval", type=int, default=30)
    d.add_argument("--once", action="store_true")
    d.add_argument("--dry-run", action="store_true")
    d.add_argument("--saver-cmd", default="")
    d.add_argument("--critical-cmd", default="")
    d.add_argument("--shutdown-cmd", default="shutdown -h now")

    t = sub.add_parser("status", help="show the last battery state written by the power daemon")
    t.add_argument("--state", default="/run/ark-device/state.json")
    t.add_argument("--max-age", type=int, default=120, help="seconds after which the state counts as stale")
    t.add_argument("--json", action="store_true")

    args = p.parse_args(argv)

    if args.cmd == "ask":
        cdir = os.path.join(args.ark, "content") if args.lang == "de" else os.path.join(args.ark, "content", args.lang)
        if not os.path.isdir(cdir):
            print("content folder not found: %s (run scripts/setup.sh first)" % cdir, file=sys.stderr)
            return 2
        res = ask.Index(ask.load_sections(cdir)).search(" ".join(args.query), args.k)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=1))
        else:
            for x in res or [{"page": "-", "heading": "no match", "text": "", "file": ""}]:
                print("## %s > %s  (%s)\n%s\n" % (x["page"], x["heading"], x["file"], x["text"][:600]))
        return 0

    if args.cmd == "runtime":
        try:
            e = runtime.estimate(args.battery_wh, args.load_w, args.panel_w, args.sun_hours, duty=args.duty)
        except ValueError as ex:
            print("error:", ex, file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(e, indent=1))
        else:
            print("Usable energy:   %s Wh" % e["usable_wh"])
            print("Runtime on battery: %s h" % e["hours_on_battery"])
            print("Per day: use %s Wh, solar %s Wh, balance %s Wh" % (e["day_use_wh"], e["day_solar_wh"], e["day_balance_wh"]))
            print("Sustainable with solar." if e["sustainable"] else "Not sustainable: battery lasts about %s days with this solar input." % e["autonomy_days"])
        return 0

    if args.cmd == "status":
        st = power.read_state(args.state, max_age=args.max_age)
        if st is None:
            print("no state at %s (is the power daemon running?)" % args.state, file=sys.stderr)
            return 3
        if args.json:
            print(json.dumps(st))
        else:
            print("Battery: %d%% (%s)  mode: %s  updated %ds ago%s" % (
                st["percent"], "charging" if st["charging"] else "discharging", st["mode"], st["age"],
                "  STALE: daemon may be stopped" if st["stale"] else ""))
        return 4 if st["stale"] else 0

    if args.cmd == "serve":
        if not os.path.isdir(args.ark):
            print("Offline-Ark not found at %s (run scripts/setup.sh first)" % args.ark, file=sys.stderr)
            return 2
        serve.serve(args.ark, args.state, os.path.join(args.ark, "content"), port=args.port)
        return 0

    if args.cmd == "power":
        src = power.read_sysfs if args.source == "sysfs" else (lambda: power.read_file(args.source))
        actions = {"saver": args.saver_cmd, "critical": args.critical_cmd, "shutdown": args.shutdown_cmd}
        power.run(args, src, args.state, args.interval, args.once, args.dry_run, actions)
        return 0


if __name__ == "__main__":
    sys.exit(main())
