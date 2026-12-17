"""Prepare and verify local Somnium voice assets."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path
from app import MODEL_FILES, ASSET_FILES

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "voice-assets"
LOCK = ROOT / "voice-assets-lock.json"

REVISION = "5332fcc35e32a33b86612b9a57a89be7906102b1"

parser = argparse.ArgumentParser()
parser.add_argument("--verify", action="store_true")
args = parser.parse_args()


def calculate_hashes():
    result = {}
    for name in sorted(ASSET_FILES):
        path = ASSETS / name
        if not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError(f"Missing or empty file: {name}")
        with path.open("rb") as f:
            result[name] = hashlib.file_digest(f, "sha256").hexdigest()
    return result


if args.verify:
    expected = json.loads(LOCK.read_text(encoding="utf-8"))
    actual = calculate_hashes()

    if expected["revision"] != REVISION:
        raise RuntimeError("Model revision mismatch")

    if expected["sha256"] != actual:
        raise RuntimeError("SHA-256 verification failed")

    print(f"Verified: {len(actual)} files")
    raise SystemExit(0)


ASSETS.mkdir(exist_ok=True)

subprocess.run(
    [
        "npm.cmd" if os.name == "nt" else "npm",
        "ci",
        "--ignore-scripts",
        "--no-audit",
        "--no-fund",
    ],
    cwd=ROOT,
    check=True,
)

for name in sorted(ASSET_FILES):
    if "/" in name:
        continue

    for folder in [
        "node_modules/@huggingface/transformers/dist",
        "node_modules/onnxruntime-web/dist",
    ]:
        source = ROOT / folder / name
        if source.is_file():
            shutil.copy2(source, ASSETS / name)
            break
    else:
        raise RuntimeError(f"Required runtime file missing: {name}")

for name in sorted(MODEL_FILES):
    dest = ASSETS / "models/Xenova/whisper-tiny" / name
    dest.parent.mkdir(parents=True, exist_ok=True)

    url = (
        "https://huggingface.co/Xenova/whisper-tiny/resolve/"
        + REVISION + "/" + name
    )

    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"Downloading: {name}")
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(dest)

manifest = {
    "revision": REVISION,
    "sha256": calculate_hashes(),
}

LOCK.write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8",
)

print(f"Voice assets ready: {len(manifest['sha256'])} files")
