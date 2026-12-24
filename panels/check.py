"""Recount the published PreplayWM panels using only the Python standard library."""
import csv
import hashlib
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def require(ok, label):
    if not ok:
        raise ValueError(label)


def main():
    for line in (HERE / "SHA256SUMS").read_text("ascii").splitlines():
        digest, name = line.split("  ")
        require(Path(name).name == name, "filename")
        content = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(content).hexdigest() == digest, name)

    panels = read("summary.csv")
    rows = read("episodes.csv")
    names = [s["suite"] for s in panels]
    require(len(names) == len(set(names)) == 13, "suite count")
    require([(r["suite"], int(r["task"])) for r in rows] ==
            [(n, i) for n in names for i in range(50)], "task order")
    for s in panels:
        group = [r for r in rows if r["suite"] == s["suite"]]
        steps = [int(r["first_step"]) for r in group]
        early = sum(int(r["first_step"]) <= int(r["early_limit"]) for r in group)
        final = sum(1 <= int(r["first_step"]) <= int(r["limit"]) for r in group)
        require(all(r["condition"] == s["condition"] for r in group), "condition")
        require(early == int(s["early"]) and final == int(s["reached"]), "goals")
        require(statistics.median(steps) == float(s["median_step"]), "median")
        require(sum(steps) == int(s["actions"]), "action count")
        for r in group:
            require(1 <= int(r["first_step"]) <= int(r["limit"]), "first step")
            require(len(bytes.fromhex(r["record_sha256"])) == 32, "digest")
            for k in ("controller_ms", "elapsed_s", "process_s", "package_j", "peak_bytes"):
                if r[k]:
                    require(math.isfinite(float(r[k])) and float(r[k]) >= 0, k)
        print(s["suite"], "early", early, "final", final, s["condition"])

    wall = [r for r in rows if r["suite"] == "ogbcube_2b_ood_invisible_3d_wall"]
    for a, b in zip(wall, read("../episodes.csv"), strict=True):
        require((a["task"], a["first_step"], a["blocked_steps"]) ==
                (b["task"], b["first_step"], b["wall_hits"]), "wall study")
    replay = read("replay.csv")
    expected = [r for r in rows if r["suite"] in {
        "ogbcube_1b_hard_3d_pickplace", "ogbcube_2c_ood_2p5x_mass",
        "pusht_1b_hard_contact", "pusht_2b_ood_invisible_bar_truepush"}]
    require(len(expected) == len(replay) == 200, "replay panel")
    for a, b in zip(expected, replay, strict=True):
        require(all(a[k] == b[k] for k in ("task", "suite", "first_step")), "row")
        require(b["first_step"] == b["replay_step"] == b["frame_count"], "replay")
        require(0 <= int(b["matched_frames"]) <= int(b["frame_count"]), "frames")
    print("Matching first steps", len(replay))
    print("Matching frames", sum(int(r["matched_frames"]) for r in replay),
          "of", sum(int(r["frame_count"]) for r in replay))
    comparison = read("mass-comparison.csv")
    require([int(r["task"]) for r in comparison] == list(range(50)), "comparison")
    require(all(r["simulator_valid"] in ("0", "1") and
                (not r["first_step"] or (r["simulator_valid"] == "1" and
                 1 <= int(r["first_step"]) <= 140)) for r in comparison), "validity")
    print("Unmodified mass wrapper", sum(int(r["simulator_valid"]) for r in comparison),
          "valid trials,", sum(bool(r["first_step"]) for r in comparison), "goals")


if __name__ == "__main__":
    main()
