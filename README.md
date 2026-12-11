# Offline-Ark Device Survival

**Run [Offline-Ark](https://github.com/algebrainx/offline-ark) on a battery and solar powered device. No internet, no cloud.**

🇬🇧 English · [🇩🇪 Deutsch](README.de.md)

![python](https://img.shields.io/badge/python-3.8%2B-1d1d1f?style=flat-square) ![dependencies](https://img.shields.io/badge/dependencies-0-1d1d1f?style=flat-square) ![license](https://img.shields.io/badge/license-MIT-1d1d1f?style=flat-square)

Offline-Ark is an emergency website with 38 tools and knowledge pages in four languages. This repo is the **device edition**: it turns a small computer with a battery into a box that serves Offline-Ark to every phone nearby over its own Wi-Fi, watches its battery, and shuts down safely.

Offline-Ark is **not copied** here. `scripts/setup.sh` fetches it into `vendor/offline-ark`, so you always get the current version and credit stays with that repo.

## What you get

| Part | What it does |
|---|---|
| `serve` | Serves Offline-Ark on the local network (port 8080) plus `/device/status.json` (battery, mode) and `/device/ask?q=...` |
| `power` | Battery daemon: reads the charge, switches modes `normal / saver / critical / shutdown`, shuts down before the battery dies |
| `ask` | Offline keyword search (BM25) over the Offline-Ark knowledge pages with source per hit. No AI model required |
| `runtime` | Battery runtime and solar balance calculator |
| `scripts/hotspot.sh` | Starts a Wi-Fi hotspot so phones connect without a router |
| `deploy/` | systemd services for autostart |

Python standard library only. Tested on Python 3.9 and 3.12.

## Quick start

```bash
git clone https://github.com/algebrainx/offline-ark-device-survival
cd offline-ark-device-survival
./scripts/setup.sh                 # fetches Offline-Ark into vendor/
python -m ark_device serve         # open http://<device-ip>:8080
```

On the device, with autostart and hotspot:

```bash
sudo ./scripts/setup.sh --install                       # services: ark-web, ark-power
sudo ./scripts/hotspot.sh "Offline-Ark" "your-password" # phones open http://10.42.0.1:8080
```

### Ask a question from the terminal

```bash
python -m ark_device ask Wasser abkochen          # German pages (default)
python -m ark_device ask --lang en purify water
```

It returns the best matching sections with page, heading and file. It is a search, not a chatbot: it only repeats what Offline-Ark's pages say.

### Plan your power

```bash
python -m ark_device runtime --battery-wh 37 --load-w 2 --panel-w 20 --sun-hours 1
```

### Battery daemon

```bash
python -m ark_device status                                      # last battery state (exit 4 if stale); add --json
python -m ark_device power --once --dry-run                    # reads /sys/class/power_supply
python -m ark_device power --source /run/sensor.json           # {"percent": 63, "charging": true} or {"voltage": 3.85}
```

| Battery | Mode | Default action |
|---|---|---|
| above 40 % | normal | none |
| 21-40 % | saver | `--saver-cmd` (for example turn off extras) |
| 9-20 % | critical | `--critical-cmd` |
| 8 % or less, not charging | shutdown | `--shutdown-cmd` (default `shutdown -h now`) |

## Hardware

See [docs/hardware.md](docs/hardware.md). Any board with Python and Wi-Fi works; a battery board that reports its charge to Linux is the only special requirement. **Lithium cells need care. Read the safety notes.**

## Limits

- The power daemon reads what Linux reports. Boards that only expose an I²C chip (for example INA219) need a small sensor script that writes the JSON file (percent or cell voltage; the voltage-to-percent curve is a rough estimate); none is included yet.
- Runtime numbers are estimates. Measure your real load.
- Not a replacement for emergency services. In an emergency call **112**.

## Tests

```bash
python -m unittest discover -s tests
```

## License

MIT for the code in this repo. Offline-Ark has its own license and content sources, see its repository.
