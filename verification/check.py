"""Recount the posted trajectories and, optionally, the GitHub-hosted simulator log."""

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = json.loads((ROOT / "verification/protocol.json").read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError(what)


def table(file, key):
    text = (ROOT / file).read_text("utf8")
    require(hashlib.sha256(text.encode()).hexdigest() == P[key], file)
    return list(csv.DictReader(io.StringIO(text)))


def verify():
    rows = table("episodes.csv", "episodes_sha256")
    steps = table("verification/measurements.csv", "measurements_sha256")
    require([int(r["task"]) for r in rows] == list(range(50)), "task order")
    offset = 0
    for i, r in enumerate(rows):
        n = int(r["first_step"])
        require(
            1 <= n <= P["episode_limit"]
            and re.fullmatch("[a-f0-9]{64}", r["actions_sha256"]),
            "episode fields",
        )
        block = steps[offset : offset + n]
        require(len(block) == n, "measurements")
        for j, t in enumerate(block, 1):
            require((int(t["task"]), int(t["step"])) == (i, j), "command order")
            d = float(t["goal_distance_m"])
            require(
                math.isfinite(d) and d >= 0 and (d <= 0.04) == (j == n), "goal crossing"
            )
            require(
                int(t["wall_hits"]) == 0 and 0 <= float(t["controller_ms"]) < 1e6,
                "telemetry",
            )
        require(
            int(r["wall_hits"]) == 0
            and r["final_distance_m"] == block[-1]["goal_distance_m"],
            "final state",
        )
        require(
            abs(
                sum(float(t["controller_ms"]) for t in block)
                - float(r["controller_ms"])
            )
            < 0.00001,
            "timing",
        )
        offset += n
    require(len(steps) == offset, "unexpected records")
    return rows, steps


def hosted(rows, logged):
    require(len(logged) == len(rows), "episode count")
    for i, outcome in enumerate(logged):
        require(
            outcome["task"] == i
            and type(outcome["wall_hits"]) is int
            and outcome["wall_hits"] >= 0,
            "outcome",
        )
        n = outcome["first_step"]
        require(
            n is None or (type(n) is int and 1 <= n <= int(rows[i]["first_step"])),
            "termination",
        )
    return dict(
        episodes=len(logged),
        goals=sum(x["first_step"] is not None for x in logged),
        same_first=sum(
            x["first_step"] == int(r["first_step"]) for x, r in zip(logged, rows)
        ),
        wall_hits=sum(x["wall_hits"] for x in logged),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--log", type=Path)
    p.add_argument("--hosted", type=Path)
    a = p.parse_args()
    rows, steps = verify()
    n = [int(r["first_step"]) for r in rows]
    print(
        f"Recorded {sum(x <= 100 for x in n)}/{len(n)} by 100 actions. Median {statistics.median(n)}, latest {max(n)}. Wall hits {sum(int(r['wall_hits']) for r in rows)}."
    )
    print(
        f"Actions {len(steps)}, controller {sum(float(r['controller_ms']) for r in rows) / 1000:.3f} s, elapsed {sum(float(r['elapsed_s']) for r in rows):.3f} s, package {sum(float(r['package_j']) for r in rows) / 3600:.4f} Wh."
    )
    observed = None
    if a.log:
        raw = a.log.read_bytes()
        text = raw.decode(
            "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        )
        observed = [
            json.loads(line.split("WALL_RESULT ", 1)[1])
            for line in text.splitlines()
            if "WALL_RESULT {" in line
        ]
        totals = [
            json.loads(line.split("WALL_TOTAL ", 1)[1])
            for line in text.splitlines()
            if "WALL_TOTAL {" in line
        ]
        require(totals == [hosted(rows, observed)], "runner summary")
    if a.hosted:
        saved = json.loads(a.hosted.read_bytes())
        if observed is not None:
            require(observed == saved, "different hosted records")
        observed = saved
    if observed is not None:
        print("Replay", hosted(rows, observed))
