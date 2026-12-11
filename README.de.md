# Offline-Ark Device Survival

**[Offline-Ark](https://github.com/algebrainx/offline-ark) auf einem Gerät mit Akku und Solar betreiben. Ohne Internet, ohne Cloud.**

[🇬🇧 English](README.md) · 🇩🇪 Deutsch

Offline-Ark ist eine Notfall-Webseite mit 38 Werkzeugen und Wissensseiten in vier Sprachen. Dieses Repo ist die **Geräte-Ausgabe**: Ein kleiner Computer mit Akku verteilt Offline-Ark über ein eigenes WLAN an alle Handys in der Nähe, überwacht den Akku und fährt rechtzeitig sauber herunter.

Offline-Ark wird hier **nicht kopiert**. `scripts/setup.sh` lädt es nach `vendor/offline-ark`. So bekommst du immer den aktuellen Stand, und die Urheberschaft bleibt bei diesem Repo.

## Was drin ist

| Teil | Aufgabe |
|---|---|
| `serve` | Liefert Offline-Ark im lokalen Netz (Port 8080) plus `/device/status.json` (Akku, Modus) und `/device/ask?q=...` |
| `power` | Akku-Dienst: liest den Ladestand, schaltet `normal / saver / critical / shutdown` und fährt vor dem Leerwerden herunter |
| `ask` | Offline-Stichwortsuche (BM25) über die Wissensseiten von Offline-Ark mit Quelle je Treffer, ohne KI-Modell |
| `runtime` | Rechner für Akkulaufzeit und Solarbilanz |
| `scripts/hotspot.sh` | Startet einen WLAN-Hotspot, damit Handys ohne Router verbinden |
| `deploy/` | systemd-Dienste für den Autostart |

Nur Python-Standardbibliothek, getestet mit Python 3.9 und 3.12.

## Schnellstart

```bash
git clone https://github.com/algebrainx/offline-ark-device-survival
cd offline-ark-device-survival
./scripts/setup.sh                 # lädt Offline-Ark nach vendor/
python -m ark_device serve         # http://<Geräte-IP>:8080 öffnen
python -m ark_device status        # letzter Akkustand (Exit 4 = veraltet), --json möglich
```

Auf dem Gerät mit Autostart und Hotspot:

```bash
sudo ./scripts/setup.sh --install
sudo ./scripts/hotspot.sh "Offline-Ark" "dein-passwort"   # Handy öffnet http://10.42.0.1:8080
```

### Frage im Terminal

```bash
python -m ark_device ask Wasser abkochen
```

Das ist eine Suche und kein Chatbot. Es wiederholt nur, was auf den Offline-Ark-Seiten steht.

### Strom planen

```bash
python -m ark_device runtime --battery-wh 37 --load-w 2 --panel-w 20 --sun-hours 1
```

Sonnenstunden in Deutschland: etwa 1 im Winter, 4 bis 5 im Sommer.

### Akku-Dienst

| Akku | Modus | Aktion |
|---|---|---|
| über 40 % | normal | keine |
| 21–40 % | saver | `--saver-cmd` |
| 9–20 % | critical | `--critical-cmd` |
| höchstens 8 %, lädt nicht | shutdown | `--shutdown-cmd` (Standard `shutdown -h now`) |

## Hardware und Sicherheit

Siehe [docs/hardware.md](docs/hardware.md). **Lithium-Akkus brauchen Sorgfalt, lies die Sicherheitshinweise.**

## Grenzen

- Der Akku-Dienst liest, was Linux meldet. Boards mit reinem I²C-Chip (zum Beispiel INA219) brauchen ein kleines Sensor-Skript, das die JSON-Datei schreibt. Ein solches Skript ist noch nicht dabei.
- Laufzeiten sind Schätzungen. Miss deine echte Last.
- Kein Ersatz für den Notruf. Im Notfall **112** anrufen.

## Lizenz

MIT für den Code in diesem Repo. Offline-Ark hat eine eigene Lizenz, siehe dort.
