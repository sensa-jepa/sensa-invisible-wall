# Visual control across PreplayWM task panels

[Technical report, Appendix A](../SenSa-Invisible-Wall.pdf#page=4) · [Panel summaries](summary.csv) · [Episode records](episodes.csv) · [Replay records](replay.csv) · [Mass comparison](mass-comparison.csv)

SenSa reached **600 of 600 goals** across twelve development panels. At the shorter limits it reached **599 of 600**. One invisible-bar task took 118 actions. The original 50 invisible-wall episodes are included once. These are PreplayWM tasks, distinct from the four H-JEPA visual planning benchmarks.

| Environment | Condition | Limits in actions | Early | Final | Median first step |
|---|---|---:|---:|---:|---:|
| Cube | Pick and place | 80 / 100 | 50 | 50 | 16 |
| Cube | Invisible wall | 100 / 100 | 50 | 50 | 65.5 |
| Push-T | Hard contact | 80 / 100 | 50 | 50 | 17.5 |
| Push-T | Invisible bar | 100 / 140 | 49 | 50 | 34.5 |
| Push-T | Double mass | 100 / 140 | 50 | 50 | 18 |
| Reacher | Long swing | 80 / 100 | 50 | 50 | 26 |
| Reacher | Invisible arc | 100 / 140 | 50 | 50 | 62 |
| Reacher | Double damping | 100 / 140 | 50 | 50 | 44 |
| TwoRoom | Cross doorway | 80 / 100 | 50 | 50 | 44 |
| TwoRoom | Red wall | 100 / 140 | 50 | 50 | 35 |
| TwoRoom | Invisible glass | 100 / 140 | 50 | 50 | 47 |
| TwoRoom | Doorway and glass | 100 / 140 | 50 | 50 | 77 |

## Study design

Each panel comprises 50 [public tasks](https://huggingface.co/datasets/Zihan-Zoe/PreplayWM-OOD/tree/cd14112f9adcca4af9fe2e5caf6893c565f4214d/suites) in file order. The early and final counts use the same trajectory, ending at first success. The wall study retains its published 100-action limit. Other limits correspond to the endpoints reported in [Table 7](https://arxiv.org/abs/2612.21260). The procedure uses SenSa's own planning schedule and environment-specific visual adapters.

The fixed SenSa core receives current and target RGB images through the adapters. The evaluator handles simulator state and task labels. We retained complete previously measured panels and reran complete panels when revising an adapter. The published panels informed development. They measure performance on known tasks.

- **Cube.** The original wall study used a detour controller. The other Cube panels use a depth-aware visual adapter calibrated on independently sampled poses. The target radius is 4 cm.
- **Push-T.** A visual contact adapter replans based on observed motion. The evaluator applies the native position and orientation criteria after the obstacle response.
- **Reacher.** The angle criterion is less than 0.05 radians per joint after the obstacle response. The dm-control environment uses MuJoCo 3.4.0.
- **TwoRoom.** The goal radius is 16 pixels. A position alias connects the obstacle wrapper to the simulator. The renderer draws the red wall when its visibility flag is set.

## Separate higher-mass Cube control

The [released wrapper](https://github.com/Zihan-Zoe/PreplayWM/blob/9ed4ab2ad5a4ee11cbf6ea4ae3beda4a3e47ca48/preplaywm/ood_wrappers.py) changes mass and inertia. With a 2.5× multiplier in MuJoCo 3.14.0, 43 of 50 trials triggered an instability warning or simulation-clock discontinuity. Six of the seven uninterrupted trials reached the goal. The [comparison file](mass-comparison.csv) retains all 50 attempts. An empty first step with simulator_valid equal to zero indicates interrupted simulation.

We separately recomputed mass-dependent constants with mj_setConst on temporary data and restored the original camera extent and center. We checked positions, velocities, mass and the initial image, then tracked the simulator clock, warnings and camera updates. The same controller reached **50/50** goals within 100 actions in this configuration. The rows marked **refreshed** are excluded from the twelve-panel total.

## What was checked

A local fixed-action replay covered the two revised Push-T panels, Cube pick and place, and the higher-mass control. All 200 episodes reproduced the first successful step. Of 4,697 RGB frames, 4,656 matched byte for byte. The largest observed Cube distance difference was below 0.000001 m. The [original wall check](../verification/README.md) ran separately on GitHub Actions.

Run the following command from the repository root with Python 3.11 or later.

```sh
python -I -B panels/check.py
```

The checker verifies file digests, task coverage, budget counts, medians, the original wall records and the fixed-action replay table. It recounts published data. The [interactive evaluator](../CLIENT.md) covers the original wall study. The additional panels are available here as recorded measurements.

**Telemetry.** Controller time sums calls to the visual policy. Elapsed time and process time include the simulator. Peak memory is the process high-water mark in bytes. Processor package energy includes concurrent work. Blank readings indicate unavailable measurements. The task and record digests identify the corresponding inputs and private records.
