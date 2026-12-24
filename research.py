"""Run an editable PreplayWM experiment with SenSa and record all results locally."""

from pathlib import Path
import argparse
import sys
import hashlib
import ssl
import shutil
import json
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def panel(tasks, repeat):
    if (
        not tasks
        or len(tasks) > 50
        or len(set(tasks)) != len(tasks)
        or any(type(t) is not int or not 0 <= t < 50 for t in tasks)
    ):
        raise ValueError("Choose distinct task indices from 0 to 49")
    if type(repeat) is not int or not 1 <= repeat <= 3:
        raise ValueError("Choose one to three repetitions")
    return [(t, n + 1) for n in range(repeat) for t in tasks]


def run(tasks, repeat, out):
    from verification.preflight import check
    check("wall")
    import evaluator
    from sensa import session
    from verification.report import movie, export
    from verification.footage import Frames
    from PIL import features
    import imageio_ffmpeg

    imageio_ffmpeg.get_ffmpeg_exe()
    if not (ssl.HAS_PSK and features.check("webp") and shutil.which("gh")):
        raise RuntimeError("See CLIENT.md for Python, WebP and GitHub CLI requirements")
    pairs = panel(tasks, repeat)
    limit = evaluator.P["episode_limit"]
    if out.exists():
        raise FileExistsError("Choose an unused output directory.")
    world, items = evaluator.load()
    rows, calls = [], []
    with evaluator.managed_world(world):
        out.mkdir(parents=True, exist_ok=False)
        files = [
            "research.py",
            "evaluator.py",
            "sensa.py",
            "verification/channel.py",
            "verification/access.py",
            "verification/protocol.json",
            "verification/footage.py",
            "verification/report.py",
            "verification/reproduction.py",
            "verification/evidence.py",
            "verification/preflight.py",
        ]

        def digests():
            return {
                name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                for name in files
            }

        meta = dict(
            started=datetime.now(timezone.utc).isoformat(),
            panel=pairs,
            protocol=evaluator.P,
            files=digests(),
        )
        with session(len(pairs), directory=out) as policy:
            meta["session_nonce"] = policy.nonce
            (out / "experiment.json").write_text(
                json.dumps(meta, indent=2), encoding="utf8"
            )
            for task, rep in pairs:
                stem = f"wall-{task:02d}-{rep}"
                frames = Frames(world, items[task], task)
                result = evaluator.episode(world, items[task], policy, limit, frames)
                frames.save(out / (stem + ".webp"))
                row = dict(task=task, repeat=rep, **result, recording=stem)
                steps = [
                    dict(
                        task=task,
                        repeat=rep,
                        step=n,
                        controller_ms=ms,
                        roundtrip_ms=roundtrip,
                        **{f"action_{j}": v for j, v in enumerate(a)},
                    )
                    for n, ms, roundtrip, *a in policy.calls
                ]
                (out / (stem + ".json")).write_text(
                    json.dumps(dict(episode=row, actions=steps), allow_nan=False),
                    encoding="utf8",
                )
                rows.append(row)
                calls.extend(steps)
                print(
                    f"Task {task} · repeat {rep} · first step {row['first_step']} · wall hits {row['wall_hits']}",
                    flush=True,
                )
    if digests() != meta["files"]:
        raise RuntimeError("Experiment source changed while running")
    for row in rows:
        movie(out / (row["recording"] + ".webp"))
    print(json.dumps(export(out, rows, calls, limit), indent=2))
    from verification.reproduction import seal
    seal(out)
    print("Local results", out / "index.html")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    g = p.add_mutually_exclusive_group()
    g.add_argument(
        "--tasks", type=int, nargs="+", help="distinct task indices, 0 to 49"
    )
    g.add_argument("--all", action="store_true", help="all 50 fixed tasks in order")
    p.add_argument("--repeat", type=int, choices=(1, 2, 3), default=1)
    p.add_argument("--out", type=Path, default=Path("trial-001"))
    args = p.parse_args()
    run(
        list(range(50)) if args.all else (args.tasks or [0]),
        args.repeat,
        args.out.resolve(),
    )
