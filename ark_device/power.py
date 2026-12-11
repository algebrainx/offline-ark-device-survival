"""Battery policy: pick a power mode from the charge level and act on it."""
import glob, json, os, subprocess, time

from . import battery

MODES = ("normal", "saver", "critical", "shutdown")


def decide(percent, charging=False, saver=40, critical=20, shutdown=8):
    """Map a battery percentage to a mode. Charging never triggers shutdown."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be 0-100")
    if not charging and percent <= shutdown:
        return "shutdown"
    if percent <= critical:
        return "critical"
    if percent <= saver:
        return "saver"
    return "normal"


def read_sysfs(root="/sys/class/power_supply"):
    """Return (percent, charging) from the first battery found, or None."""
    for d in sorted(glob.glob(os.path.join(root, "*"))):
        try:
            if open(os.path.join(d, "type")).read().strip() != "Battery":
                continue
            pct = int(open(os.path.join(d, "capacity")).read().strip())
            status = open(os.path.join(d, "status")).read().strip()
            return pct, status in ("Charging", "Full")
        except (OSError, ValueError):
            continue
    return None


def read_file(path):
    """Read {"percent": 63, "charging": true} or {"voltage": 3.85, "charging": false}
    written by an external sensor script (e.g. INA219). A voltage is converted with battery.lipo_percent."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    pct = int(d["percent"]) if "percent" in d else battery.lipo_percent(float(d["voltage"]))
    return pct, bool(d.get("charging", False))


def write_state(path, percent, charging, mode):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"percent": percent, "charging": charging, "mode": mode, "time": int(time.time())}, f)
    os.replace(tmp, path)


def read_state(path, now=None, max_age=120):
    """Read the state file written by the daemon. Adds 'age' (seconds) and 'stale'.
    Returns None if the file is missing or unreadable."""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        d["age"] = max(0, int((now if now is not None else time.time()) - d["time"]))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    d["stale"] = d["age"] > max_age
    return d


def run(args, source, state_path, interval=30, once=False, dry_run=False, actions=None, **limits):
    """Poll the battery, write the state file and run the action for each mode change."""
    actions = actions or {}
    last = None
    while True:
        reading = source()
        if reading is None:
            print("no battery reading available")
        else:
            pct, charging = reading
            mode = decide(pct, charging, **limits)
            write_state(state_path, pct, charging, mode)
            if mode != last:
                print("battery %d%% charging=%s -> %s" % (pct, charging, mode))
                cmd = actions.get(mode)
                if cmd and not dry_run:
                    subprocess.call(cmd, shell=True)
                elif cmd:
                    print("dry-run: would run:", cmd)
                last = mode
            if mode == "shutdown":
                return mode
        if once:
            return last
        time.sleep(interval)
