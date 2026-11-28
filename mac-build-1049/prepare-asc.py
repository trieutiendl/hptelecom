import json
import pathlib
import re
import os

delivery = json.loads(os.environ["HP_MAP_MAC_ASC_UPLOAD_1049"])
key_id = delivery.get("keyId", "")
issuer_id = delivery.get("issuerId", "")
if not re.fullmatch(r"[A-Z0-9]{10}", key_id):
    raise ValueError("Invalid App Store Connect API key ID")
if not re.fullmatch(r"[0-9a-fA-F-]{36}", issuer_id):
    raise ValueError("Invalid App Store Connect issuer ID")
p8 = delivery.get("p8", "")
if "-----BEGIN PRIVATE KEY-----" not in p8 or "-----END PRIVATE KEY-----" not in p8:
    raise ValueError("Invalid App Store Connect API private key")

key_dir = pathlib.Path.home() / ".appstoreconnect" / "private_keys"
key_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
key_path = key_dir / f"AuthKey_{key_id}.p8"
key_path.write_text(p8, encoding="utf-8")
key_path.chmod(0o600)

work = pathlib.Path(os.environ["RUNNER_TEMP"]) / "hp-map-mac-private-keys"
work.mkdir(mode=0o700, parents=True, exist_ok=True)
(work / "api.env").write_text(
    f"HP_MAP_MAC_ASC_KEY_ID={key_id}\n"
    f"HP_MAP_MAC_ASC_ISSUER_ID={issuer_id}\n",
    encoding="utf-8",
)
print("App Store Connect upload key is ready.")
