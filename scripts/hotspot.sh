#!/usr/bin/env bash
# Open a Wi-Fi hotspot so phones can reach Offline-Ark without any router (needs NetworkManager).
# usage: sudo scripts/hotspot.sh "Offline-Ark" "choose-a-password-8+"
set -euo pipefail
SSID="${1:-Offline-Ark}"; PASS="${2:?password with at least 8 characters required}"
[ "${#PASS}" -ge 8 ] || { echo "password too short"; exit 1; }
nmcli device wifi hotspot ssid "$SSID" password "$PASS"
echo "Hotspot '$SSID' is up. Open http://10.42.0.1:8080 on your phone."
