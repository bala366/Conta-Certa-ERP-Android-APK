#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python -B teste.py
node --check app/src/main/assets/main.js
if [[ ! -f "$ANDROID_HOME/platforms/android-35/android.jar" || ! -x "$ANDROID_HOME/build-tools/35.0.0/apksigner" ]]; then
  sdk="${ANDROID_HOME}/cmdline-tools/latest/bin/sdkmanager"
  if [[ ! -x "$sdk" ]]; then sdk="$(command -v sdkmanager)"; fi
  "$sdk" "platforms;android-35" "build-tools;35.0.0"
fi
gradle --no-daemon :app:assembleRelease
