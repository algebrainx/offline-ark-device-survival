# Hardware / Hardware

No special board is required. Anything that runs Python 3.8+ and Wi-Fi works: Raspberry Pi Zero 2 W / 3 / 4 / 5, Orange Pi Zero 2W, an old laptop, or a phone with Termux.
Es braucht kein bestimmtes Board. Alles mit Python 3.8+ und WLAN reicht.

## Parts / Teile

| Part | Notes |
|---|---|
| Single-board computer | 1 GB RAM is plenty. Offline-Ark is plain HTML and needs no database. |
| Battery + charging board (UPS HAT) | Choose one that reports its charge to Linux (`/sys/class/power_supply`) or write `{"percent": 63, "charging": true}` to a file from your own sensor script and use `--source file.json`. |
| Solar panel (optional) | 10-20 W for a small device. Use a charge controller made for your battery type. |
| Case | Ventilated, protected from rain. |

## Power budget / Strombudget

```
python -m ark_device runtime --battery-wh 37 --load-w 2 --panel-w 20 --sun-hours 1
```
Typical sun hours in Germany: about 1 in winter, 4-5 in summer. Measure your real load with a USB power meter; do not trust datasheets.

## Safety / Sicherheit

- Lithium cells can catch fire if damaged, short-circuited or charged wrongly. Use a ready-made charging board with protection circuit and follow its instructions.
- Never leave a charging device unattended on a flammable surface.
- This project is a convenience, not a replacement for official emergency services. In an emergency call 112.
