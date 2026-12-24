"""Download only the pinned PreplayWM wrapper and the 50-task Cube suite."""

from pathlib import Path
import json
import hashlib
import urllib.request
import time

ROOT = Path(__file__).resolve().parents[1]
P = json.loads((ROOT / "verification/protocol.json").read_bytes())


def fetch():
    data = ROOT / "inputs"
    data.mkdir(exist_ok=True)
    for name, key, url in [
        (
            "ood_wrappers.py",
            "wrapper_sha256",
            f"https://raw.githubusercontent.com/Zihan-Zoe/PreplayWM/{P['preplay_revision']}/preplaywm/ood_wrappers.py",
        ),
        (
            "wall.json",
            "suite_sha256",
            f"https://huggingface.co/datasets/Zihan-Zoe/PreplayWM-OOD/resolve/{P['dataset_revision']}/suites/{P['suite']}.json",
        ),
    ]:
        dest = data / name
        if not dest.exists():
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(url, timeout=35) as f:
                        b = f.read(1_000_000)
                    if hashlib.sha256(b).hexdigest() != P[key]:
                        raise ValueError(name)
                    dest.write_bytes(b)
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(3)
        if hashlib.sha256(dest.read_bytes()).hexdigest() != P[key]:
            raise ValueError(name)
        print(name, P[key])


if __name__ == "__main__":
    fetch()
