"""Score fixed recorded commands with the public simulator, without the controller."""

import base64
import hashlib
import json
import os
import sys
import zlib
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import evaluator
from verification.check import P, verify, require, hosted


class Recorded:
    def __init__(self, block):
        self.commands = iter(np.frombuffer(block, dtype="<f4").reshape((-1, 5)))

    def begin(self, goal):
        pass

    def act(self, image):
        return next(self.commands)

    def finish(self, image):
        pass


def archive():
    raw = zlib.decompress(
        base64.b64decode(os.environ.pop("WALL_ACTIONS"), validate=True)
    )
    require(hashlib.sha256(raw).hexdigest() == P["commands_sha256"], "command archive")
    rows, steps = verify()
    require(len(raw) == len(steps) * 20, "command length")
    offset = 0
    blocks = []
    for r in rows:
        stop = offset + int(r["first_step"]) * 20
        b = raw[offset:stop]
        require(
            hashlib.sha256(b).hexdigest() == r["actions_sha256"], "episode commitment"
        )
        blocks.append(b)
        offset = stop
    return rows, blocks


def replay():
    rows, blocks = archive()
    world, tasks = evaluator.load()
    observed = []
    with evaluator.managed_world(world):
        for i, block in enumerate(blocks):
            result = evaluator.episode(
                world, tasks[i], Recorded(block), len(block) // 20
            )
            outcome = dict(
                task=i, first_step=result["first_step"], wall_hits=result["wall_hits"]
            )
            print("WALL_RESULT", json.dumps(outcome), flush=True)
            observed.append(outcome)
    totals = hosted(rows, observed)
    print("WALL_TOTAL", json.dumps(totals))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## PreplayWM · Cube with an invisible wall\n\n")
            f.write(
                f"Simulator replay of **{len(observed)}** recorded episodes. The policy runs separately.\n\n"
            )
            f.write("|Goals|Matching first steps|Wall hits|\n|---:|---:|---:|\n")
            f.write(
                f"|{totals['goals']}|{totals['same_first']}|{totals['wall_hits']}|\n\n"
            )
            f.write(
                "Command archive SHA-256 `"
                + P["commands_sha256"]
                + "`\n".replace("\\", "")
            )


if __name__ == "__main__":
    replay()
