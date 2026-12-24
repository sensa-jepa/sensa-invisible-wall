# How to verify the invisible-wall results

The study and the replay answer two separate questions. The study measured a fixed SenSa controller acting on RGB observations. The [GitHub-hosted simulator](https://github.com/sensa-jepa/sensa-invisible-wall/actions/runs/51379253089) applied the recorded actions without calling the controller. To evaluate SenSa on new observations, use the [live client](../CLIENT.md).

| Check | Result | Evidence |
|---|---:|---|
| Original closed-loop goals | 50/50 | [Episode table](../episodes.csv) |
| Hosted simulator goals | 50/50 | [Hosted outcomes](hosted.json) |
| Identical first successful step | 50/50 | [Workflow log](https://github.com/sensa-jepa/sensa-invisible-wall/actions/runs/51379253089) |
| Wall hits in original study and replay | 0 and 0 | [Per-action measurements](measurements.csv) and [hosted outcomes](hosted.json) |

## Recount the data offline

From the repository root with Python 3.11 or later, run the standard-library checker.

```bash
python -I -B verification/check.py --hosted verification/hosted.json
```

The [checker](check.py) verifies the two CSV digests with normalized line endings, all 50 task indices, the order of the 3,416 steps, each terminal distance and the cumulative contact counter. It also checks the sum of controller times in each episode. The final column of the episode table commits to the five action coordinates for every step in that episode, in chronological order as little-endian 32-bit floats.

To compare the included outcomes to the GitHub runner's own lines while the log is retained, use an authenticated GitHub CLI.

```bash
gh run view 51379253089 --repo sensa-jepa/sensa-invisible-wall --log > wall.log
python -I -B verification/check.py --hosted verification/hosted.json --log wall.log
```

The log check requires one ordered outcome per task and the matching final summary. The reader can inspect [the executed workflow](../.github/workflows/replay.yml), [the replay program](replay.py) and [the simulator loop](../evaluator.py). The archived commands are supplied privately to the hosted runner by the maintainer. The replay verifies their effect in the simulator. The controller identity is declared by the operator.

## Inspect each trajectory

Open [index.html](../index.html) from a local copy of the repository. Select a task and move the action slider to inspect the recorded distance, latency and replay outcome. The reader works offline. Run `python -I -B verification/reader.py --check` to check it against the published tables.

## Geometry and scoring

The [input manifest](protocol.json) pins the public task suite, wrapper, simulator and controller identifier. Each reset restores the released goal state and start state using their joint positions and velocities. The wrapper receives the obstacle parameters only after those images are rendered. The evaluator checks the same start image before and after the wall is activated.

The native success signal must agree at each step with a cube-to-target distance of at most 0.04 m. The wrapper increments its counter once per step when the cube or gripper triggers a barrier hit. A 100-action checkpoint and a 140-action ceiling apply to one trajectory, which stops at first success. The simulator replay supplies exactly the recorded prefix for each task.

To repeat the distance analysis, download the pinned inputs and compare each task's initial three-dimensional distance with its largest post-action distance.

```bash
python -I -B verification/fetch.py
python -I -B verification/distance.py
```

To recreate the [results figure](wall-results.png), install Matplotlib and run `python -I -B verification/figure.py`. The two [example animations](../README.md#watch-the-detour) show tasks 0 and 1 in file order using their archived commands. The overhead diagnostic is drawn locally after each action. Display cadence is independent of controller timing.

## Reading the telemetry

- `first_step` is one-based. Task indices are zero-based.
- `controller_ms` in the episode table sums all action calls. In the step table it is the time for one call.
- `elapsed_s` is the recorded episode window, including reset, control, physics and rendering.
- `package_j` is energy for the CPU package during the episode window. It includes other CPU activity.
- The [interactive client](../CLIENT.md) reports controller latency and client-measured round-trip latency separately. Researcher experiments may use different machines, edits or network conditions.
