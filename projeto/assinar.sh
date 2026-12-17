#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
tool="$ANDROID_HOME/build-tools/35.0.0/apksigner"
mkdir -p apk
if [[ -z "${CHAVE:-}" ]]; then
  echo "::warning::Chave temporaria. Use somente para testar. Configure CONTA_CERTA_CHAVE antes de usar seus dados."
  export PASS="$(openssl rand -hex 20)"
  keytool -genkeypair -alias teste -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Conta Certa TESTE" -storetype PKCS12 -keystore "$tmp/app.p12" -storepass:env PASS -keypass:env PASS
  out=apk/Conta_Certa_V053_TESTE.apk
else
  export PASS="${CHAVE%%:*}"
  printf '%s' "${CHAVE#*:}" | base64 --decode > "$tmp/app.p12"
  unset CHAVE
  out=apk/Conta_Certa_V053.apk
fi
"$tool" sign --ks "$tmp/app.p12" --ks-type PKCS12 --ks-pass env:PASS --key-pass env:PASS --out "$out" projeto/app/build/outputs/apk/release/app-release-unsigned.apk
"$tool" verify --verbose --print-certs "$out"
