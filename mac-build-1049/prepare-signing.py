import base64
import datetime
import hashlib
import json
import os
import pathlib
import plistlib
import re
import secrets
import subprocess

TEAM_ID = "DX247Z5GQ8"
BUNDLE_ID = "vn.hptelecom.map"
WORK = pathlib.Path(os.environ["RUNNER_TEMP"]) / "hp-map-mac-signing"
WORK.mkdir(mode=0o700, parents=True, exist_ok=True)


def decode_field(data, name):
    value = data.get(name)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Missing signing field: {name}")
    try:
        return base64.b64decode(value, validate=True)
    except Exception as error:
        raise ValueError(f"Invalid base64 signing field: {name}") from error


def run(*args):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError("macOS signing setup failed")
    return result.stdout


signing = json.loads(os.environ["HP_MAP_MAC_SIGNING_1049"])
if signing.get("teamId") != TEAM_ID or signing.get("bundleIdentifier") != BUNDLE_ID:
    raise ValueError("The signing profile must match HP Map's App Store record")

app_p12 = WORK / "mac-app-distribution.p12"
installer_p12 = WORK / "mac-installer-distribution.p12"
profile_path = WORK / "HP-Map-MAS.provisionprofile"
app_p12.write_bytes(decode_field(signing, "applicationP12"))
installer_p12.write_bytes(decode_field(signing, "installerP12"))
profile_path.write_bytes(decode_field(signing, "profile"))

decoded = plistlib.loads(subprocess.check_output(["security", "cms", "-D", "-i", str(profile_path)]))
entitlements = decoded.get("Entitlements", {})
if decoded.get("TeamIdentifier") != [TEAM_ID]:
    raise ValueError("Provisioning profile belongs to a different Apple team")
profile_app_id = entitlements.get("application-identifier") or entitlements.get(
    "com.apple.application-identifier"
)
if profile_app_id != f"{TEAM_ID}.{BUNDLE_ID}":
    raise ValueError("Provisioning profile does not match vn.hptelecom.map")
if entitlements.get("get-task-allow", False) is not False:
    raise ValueError("A Mac App Store distribution profile is required")
if decoded.get("ExpirationDate", datetime.datetime.min) <= datetime.datetime.now():
    raise ValueError("Mac App Store provisioning profile has expired")

keychain = WORK / "hp-map-mac-signing.keychain-db"
keychain_password = secrets.token_urlsafe(36)
run("security", "create-keychain", "-p", keychain_password, str(keychain))
run("security", "set-keychain-settings", "-lut", "7200", str(keychain))
run("security", "unlock-keychain", "-p", keychain_password, str(keychain))
run("security", "import", str(app_p12), "-P", signing["applicationPassword"], "-A", "-t", "cert", "-f", "pkcs12", "-k", str(keychain))
run("security", "import", str(installer_p12), "-P", signing["installerPassword"], "-A", "-t", "cert", "-f", "pkcs12", "-k", str(keychain))
run("security", "set-key-partition-list", "-S", "apple-tool:,apple:,codesign:", "-s", "-k", keychain_password, str(keychain))
run("security", "list-keychains", "-d", "user", "-s", str(keychain))

inventory = run("security", "find-identity", "-v", str(keychain))
app_matches = re.findall(r'([0-9A-F]{40}) "([^"]*(?:Mac App Distribution|3rd Party Mac Developer Application|Apple Distribution)[^"]*)"', inventory, re.I)
installer_matches = re.findall(r'([0-9A-F]{40}) "([^"]*(?:Mac Installer Distribution|3rd Party Mac Developer Installer)[^"]*)"', inventory, re.I)
if len(app_matches) != 1 or len(installer_matches) != 1:
    raise ValueError("Expected exactly one Mac App Distribution and one Mac Installer Distribution certificate")

profile_hashes = {hashlib.sha1(certificate).hexdigest().upper() for certificate in decoded.get("DeveloperCertificates", [])}
if app_matches[0][0].upper() not in profile_hashes:
    raise ValueError("The provisioning profile does not include the selected Mac App Distribution certificate")

(WORK / "identities.env").write_text(
    f"HP_MAP_MAC_APP_IDENTITY={app_matches[0][0]}\n"
    f"HP_MAP_MAC_INSTALLER_IDENTITY={installer_matches[0][0]}\n"
    f"HP_MAP_MAS_PROFILE={profile_path}\n",
    encoding="utf-8",
)
(WORK / "keychain-path.txt").write_text(str(keychain), encoding="utf-8")
app_p12.unlink()
installer_p12.unlink()
print("Mac App Store certificates and provisioning profile are valid for HP Map.")
