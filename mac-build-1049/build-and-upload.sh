#!/bin/bash
set -euo pipefail
set +x

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$RUNNER_TEMP/hp-map-mac-package"
ENCRYPTED="$RUNNER_TEMP/hp-map-mac-source.enc"
ARCHIVE="$RUNNER_TEMP/hp-map-mac-source.zip"
SOURCE="$RUNNER_TEMP/hp-map-mac-source"
SIGNING="$RUNNER_TEMP/hp-map-mac-signing"
ASC="$RUNNER_TEMP/hp-map-mac-private-keys"
mkdir -p "$WORK" "$SOURCE"

cleanup() {
  if [[ -f "$SIGNING/keychain-path.txt" ]]; then
    HP_MAP_MAC_KEYCHAIN_PATH="$(cat "$SIGNING/keychain-path.txt")"
    export HP_MAP_MAC_KEYCHAIN_PATH
  fi
  if [[ -f "$ASC/api.env" ]]; then
    source "$ASC/api.env"
  fi
  bash "$REPO_ROOT/mac-build-1049/cleanup.sh"
}
trap cleanup EXIT

source_b64="$REPO_ROOT/mac-build-1049/HP-Map-Mac-1.0.49-source.enc.b64"
if [[ ! -f "$source_b64" ]]; then
  echo "Encrypted HP Map source archive is missing."
  exit 2
fi
base64 -D -i "$source_b64" -o "$ENCRYPTED"
node "$REPO_ROOT/mac-build-1049/crypt.cjs" decrypt "$ENCRYPTED" "$ARCHIVE"
unzip -q "$ARCHIVE" -d "$SOURCE"

cd "$SOURCE"
python3 - <<'PY'
import json
from pathlib import Path

config_path = Path("electron-builder.mas.json")
config = json.loads(config_path.read_text(encoding="utf-8"))
config.setdefault("directories", {})["app"] = "."
config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

signing_config_path = Path("electron-builder.mas.cjs")
signing_config = signing_config_path.read_text(encoding="utf-8")
installer_identity_override = "if (installerIdentity) config.mas.identity = installerIdentity;"
if installer_identity_override not in signing_config:
    raise RuntimeError("Expected MAS installer-identity override was not found")
signing_config_path.write_text(
    signing_config.replace(installer_identity_override, ""), encoding="utf-8"
)
PY
npm install --no-audit --no-fund

python3 "$REPO_ROOT/mac-build-1049/prepare-signing.py"
source "$SIGNING/identities.env"
export HP_MAP_MAC_APP_IDENTITY HP_MAP_MAC_INSTALLER_IDENTITY HP_MAP_MAS_PROFILE
bash ./build-mas.sh arm64

packages=(dist-mas/*.pkg)
if (( ${#packages[@]} != 1 )); then
  echo "Expected one signed Mac App Store package."
  exit 3
fi
pkgutil --check-signature "${packages[0]}"

python3 "$REPO_ROOT/mac-build-1049/prepare-asc.py"
source "$ASC/api.env"
xcrun altool --validate-app --file "${packages[0]}" --type macos \
  --apiKey "$HP_MAP_MAC_ASC_KEY_ID" --apiIssuer "$HP_MAP_MAC_ASC_ISSUER_ID"
xcrun altool --upload-app --file "${packages[0]}" --type macos \
  --apiKey "$HP_MAP_MAC_ASC_KEY_ID" --apiIssuer "$HP_MAP_MAC_ASC_ISSUER_ID"
echo "Upload completed. App Store Connect must finish processing the build before it appears."
