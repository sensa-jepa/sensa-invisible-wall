"""Editable experiment loop around the published PreplayWM OODCubeWrapper."""

from contextlib import contextmanager
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import numpy as np

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT / "verification/protocol.json").read_bytes())


def require(ok, what):
    if not ok:
        raise ValueError(what)


def load(inputs=ROOT / "inputs", simulator=ROOT / "H-JEPA"):
    """Keep environment state, barrier geometry, scoring and rendering on this side."""
    for name, key in [
        ("wall.json", "suite_sha256"),
        ("ood_wrappers.py", "wrapper_sha256"),
    ]:
        require(
            hashlib.sha256((inputs / name).read_bytes()).hexdigest() == P[key], name
        )
    doc = json.loads((inputs / "wall.json").read_bytes())
    tasks = doc["tasks"]
    require(
        doc["suite_name"] == P["suite"] and doc["num_tasks"] == len(tasks) == 50,
        "task suite",
    )
    require(len({(t["ep_idx"], t["step_idx"]) for t in tasks}) == 50, "task identities")
    sys.path.insert(0, str(simulator.resolve()))
    from stable_worldmodel.envs.ogbench.cube_env import CubeEnv

    spec = importlib.util.spec_from_file_location(
        "preplay_wrapper", inputs / "ood_wrappers.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = CubeEnv(
        env_type="single",
        ob_type="states",
        multiview=False,
        width=224,
        height=224,
        visualize_info=False,
        terminate_at_goal=True,
    )
    base.reset(seed=P["reset_seed"])
    return module.OODCubeWrapper(base), tasks


@contextmanager
def managed_world(world):
    """Release the offscreen renderer before Python unloads the OpenGL bindings."""
    try:
        yield world
    finally:
        base = world.unwrapped
        try:
            world.close()
        finally:
            # OGBench 1.2.1 inherits Gym's close() and keeps its renderer alive.
            renderer = getattr(base, "_renderer", None)
            if renderer is not None:
                renderer.close()
                base._renderer = None


def reset(world, task):
    base = world.unwrapped
    world.reset(seed=P["reset_seed"])
    base.set_target_pos(
        0, np.asarray(task["goal_cube_pos"]), np.asarray(task["goal_cube_quat"])
    )

    def place(prefix):
        qpos, qvel = (
            np.asarray(task[prefix + "_" + name], dtype=np.float64)
            for name in ("qpos", "qvel")
        )
        base.set_state(qpos, qvel)
        base.post_step()
        info = base.compute_ob_info()
        require(
            np.array_equal(base._data.qpos, qpos)
            and np.array_equal(base._data.qvel, qvel),
            "state restoration",
        )
        require(
            np.allclose(
                info["privileged/block_0_pos"],
                task[prefix + "_cube_pos"],
                atol=1.0e-6,
                rtol=0,
            ),
            "block position",
        )
        return base.render().copy()

    goal = place("goal")
    first = place("start")
    world.configure_ood(
        **{
            k: task[k]
            for k in (
                "bar_center",
                "bar_normal",
                "half_len",
                "half_thick",
                "z_max",
                "mass_mult",
            )
        }
    )
    require(
        np.array_equal(first, base.render())
        and not base._success
        and world.ood_hits == 0,
        "initial state",
    )
    return first, goal


def episode(world, task, policy, limit, record=None):
    """The policy sees two RGB frames. Only the evaluator reads positions and hits."""
    require(1 <= limit <= 140, "action budget")
    start = time.monotonic()
    rgb, goal = reset(world, task)
    policy.begin(goal)
    if record:
        record(0, rgb, goal, False, 0)
    for step in range(1, limit + 1):
        command = np.asarray(policy.act(rgb), dtype=np.float32)
        require(
            command.shape == (5,)
            and np.isfinite(command).all()
            and (abs(command) <= 1).all(),
            "action",
        )
        _, _, done, truncated, info = world.step(command)
        rgb = world.unwrapped.render().copy()
        distance = float(
            np.linalg.norm(
                info["privileged/block_0_pos"] - np.asarray(task["goal_cube_pos"])
            )
        )
        require(
            not truncated and bool(done) == bool(info["success"]) == (distance <= 0.04),
            "native goal",
        )
        if record:
            record(step, rgb, goal, bool(done), int(world.ood_hits))
        if done:
            break
    policy.finish(rgb)
    return dict(
        first_step=step if done else None,
        actions=step,
        wall_hits=int(world.ood_hits),
        final_distance_m=distance,
        elapsed_s=time.monotonic() - start,
    )
