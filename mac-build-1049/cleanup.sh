#!/bin/bash
set +e
if [[ -n "${HP_MAP_MAC_KEYCHAIN_PATH:-}" ]]; then
  security delete-keychain "$HP_MAP_MAC_KEYCHAIN_PATH" >/dev/null 2>&1
fi
rm -rf "$RUNNER_TEMP/hp-map-mac-signing" \
       "$RUNNER_TEMP/hp-map-mac-private-keys" \
       "$RUNNER_TEMP/hp-map-mac-source" \
       "$RUNNER_TEMP/hp-map-mac-package" \
       "$RUNNER_TEMP/hp-map-mac-build"
rm -f "$RUNNER_TEMP/hp-map-mac-source.enc" "$RUNNER_TEMP/hp-map-mac-source.zip" \
      "$HOME/.appstoreconnect/private_keys/AuthKey_${HP_MAP_MAC_ASC_KEY_ID:-}.p8"
