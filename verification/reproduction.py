"""Local run receipts and simulator initialization. No simulation data goes to the broker."""
import hashlib
import json
from pathlib import Path

if __package__:
    from .evidence import verify_service
else:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from evidence import verify_service


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    if path.is_symlink() or path.stat().st_size > 4_000_000:
        raise ValueError(f"Invalid record {path.name}")
    return json.loads(path.read_bytes())


def files(folder):
    result = {}
    for p in sorted(folder.rglob("*")):
        if p.is_symlink():
            raise ValueError("Symlinks are not supported in experiment folders")
        if p.is_file() and p != folder / "receipt.json":
            result[p.relative_to(folder).as_posix()] = digest(p)
    return result


def seal(folder):
    verify_service(folder)
    required = ("experiment.json", "actions.csv", "episodes.csv", "index.html",
                "latency.svg", "success.svg", "summary.json")
    hashes = files(folder)
    if not all(name in hashes for name in required):
        raise ValueError("Incomplete recording")
    with (folder / "receipt.json").open("x", encoding="utf-8") as fh:
        json.dump({"format": 1, "sha256": hashes}, fh, sort_keys=True, indent=2)


def verify(folder):
    r = read(folder / "receipt.json")
    if r.get("format") != 1 or r["sha256"] != files(folder):
        raise ValueError("Recording files changed, missing or added")
    verify_service(folder)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Verify a local SenSa recording")
    parser.add_argument("folder", type=Path)
    verify(parser.parse_args().folder)
    print("Service signature, action log, controller timings and local file hashes verified.")
