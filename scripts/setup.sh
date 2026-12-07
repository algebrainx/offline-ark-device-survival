#!/usr/bin/env bash
# Fetch Offline-Ark next to this repo (not copied into it) and optionally install systemd services.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -d vendor/offline-ark/.git ]; then
  git -C vendor/offline-ark pull --ff-only
else
  mkdir -p vendor
  git clone --depth 1 https://github.com/algebrainx/offline-ark.git vendor/offline-ark
fi
echo "Offline-Ark ready in vendor/offline-ark"
if [ "${1:-}" = "--install" ]; then
  [ "$(id -u)" -eq 0 ] || { echo "run with sudo for --install"; exit 1; }
  HERE="$(pwd)"
  for u in ark-web ark-power; do
    sed "s#@DIR@#$HERE#g" "deploy/$u.service" > "/etc/systemd/system/$u.service"
  done
  systemctl daemon-reload
  systemctl enable --now ark-web ark-power
  echo "services enabled: ark-web, ark-power"
fi
