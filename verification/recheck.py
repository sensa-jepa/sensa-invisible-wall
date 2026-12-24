"""Re-score a signed live session locally with the pinned simulator, without SenSa."""
import argparse
import csv
import hashlib
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import evaluator
from evaluator import require
from reproduction import read, verify
from channel import pack


class Recorded:
    def __init__(self, replies):
        self.replies = memoryview(replies)
        self.inputs = hashlib.sha256()

    def begin(self, goal):
        self.inputs.update(pack(goal.tobytes()))

    def act(self, frame):
        self.inputs.update(b"A" + pack(frame.tobytes()))
        action = np.frombuffer(self.replies[:40], dtype="<f8").astype(np.float32)
        self.replies = self.replies[48:]
        return action

    def finish(self, frame):
        self.inputs.update(b"E" + pack(frame.tobytes()))
        require(self.replies[:1] == b"K", "Different episode length")
        self.replies = self.replies[1:]


def run(folder):
    verify(folder)
    with (folder / "episodes.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    recorded = Recorded((folder / "responses.bin").read_bytes())
    goals = hits = 0
    world, items = evaluator.load()
    with evaluator.managed_world(world):
        for row in rows:
            task = int(row["task"])
            result = evaluator.episode(world, items[task], recorded, evaluator.P["episode_limit"])
            first = result["first_step"]
            require(row["first_step"] == ("" if first is None else str(first))
                    and int(row["wall_hits"]) == result["wall_hits"]
                    and int(row["actions"]) == result["actions"]
                    and abs(float(row["final_distance_m"]) - result["final_distance_m"]) < 1e-9,
                    f"Different outcome at task {task}")
            goals += int(first is not None)
            hits += result["wall_hits"]
            print(f"Task {task}, first successful action {first}, wall hits {result['wall_hits']}")
    summary = read(folder / "summary.json")
    require(not recorded.replies, "Unused responses")
    require((goals, hits) == (summary["goals"], summary["wall_hits"]), "Summary differs")
    print(f"Re-scored {goals}/{len(rows)} goals and {hits} wall hits.")
    require(recorded.inputs.hexdigest() == read(folder / "service.json")["input_sha256"],
            "Signed observation stream differs. Check renderer, simulator and compression versions.")
    print("Every byte of the reconstructed observation stream matches the signed digest.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
