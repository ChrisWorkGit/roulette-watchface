#!/usr/bin/env bash
set -euo pipefail

# Build and install the Roulette Watch Face on a Wear OS 5+ smartwatch via ADB.
# Usage: ./scripts/install_watch.sh [WATCH_IP:PORT]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
APK_PATH="$ROOT_DIR/watchface/build/outputs/apk/release/watchface-release.apk"

if [[ "${1:-}" != "" ]]; then
  echo "Connecting to Wear OS watch at $1 ..."
  adb connect "$1"
fi

if [[ ! -f "$APK_PATH" ]]; then
  echo "Building Watch Face Release APK ..."
  (cd "$ROOT_DIR" && gradle assembleRelease)
fi

echo "Installing $APK_PATH ..."
adb install -r "$APK_PATH"
echo "Fertig! Wähle 'Roulette' jetzt auf deiner Smartwatch aus."
