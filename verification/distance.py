"""Reproduce the descriptive distance analysis from task endpoints and original telemetry."""

import math
import sys
import hashlib
import json
import statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import ROOT, P, require, verify


def main():
    source = (ROOT / "inputs/wall.json").read_bytes()
    require(hashlib.sha256(source).hexdigest() == P["suite_sha256"], "suite")
    tasks = json.loads(source)["tasks"]
    rows, steps = verify()
    require(len(tasks) == len(rows), "count")
    starts = []
    excess = []
    for i, task in enumerate(tasks):
        a, b = task["start_cube_pos"], task["goal_cube_pos"]
        mid = [(x + y) * 0.5 for x, y in zip(a[:2], b[:2])]
        require(math.dist(mid, task["bar_center"]) < 1e-8, "barrier location")
        require(
            (task["half_len"], task["half_thick"], task["z_max"], task["mass_mult"])
            == (0.085, 0.012, 0.4, 1),
            "geometry",
        )
        starts.append(math.dist(a, b))
        excess.append(
            max(float(t["goal_distance_m"]) for t in steps if int(t["task"]) == i)
            - starts[-1]
        )
    print(f"Initial distances {min(starts) * 100:.2f} to {max(starts) * 100:.2f} cm")
    print(
        f"Peak distance more than 1 cm above initial distance in {sum(r > 0.01 for r in excess)} of {len(tasks)} episodes."
    )
    for threshold in (0.5, 1, 2, 4, 6, 8):
        print(
            f"Above {threshold:g} cm: {sum(100 * r > threshold for r in excess)} episodes"
        )
    print(f"Median peak excess {statistics.median(excess) * 100:.2f} cm")


if __name__ == "__main__":
    main()
