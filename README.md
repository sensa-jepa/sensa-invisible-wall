<h1 align="center">Visual Control Around an Invisible Wall<br>SenSa on PreplayWM</h1>

<p align="center">
  <a href="SenSa-Invisible-Wall.pdf"><b>Technical report</b></a> &nbsp;·&nbsp;
  <a href="CLIENT.md"><b>Run your experiment</b></a> &nbsp;·&nbsp;
  <a href="episodes.csv"><b>Episode data</b></a> &nbsp;·&nbsp;
  <a href="evaluator.py"><b>Evaluator</b></a> &nbsp;·&nbsp;
  <a href="verification/README.md"><b>Verification</b></a>
</p>

<p align="center">Gary Djigo<br><sub>Independent researcher · France</sub></p>

Can a robot move a cube around a wall it cannot see? In the [PreplayWM-OOD invisible-wall benchmark](https://huggingface.co/datasets/Zihan-Zoe/PreplayWM-OOD/blob/cd14112f9adcca4af9fe2e5caf6893c565f4214d/suites/ogbcube_2b_ood_invisible_3d_wall.json), a **40 cm wall** blocks the direct path in OGBench Cube. Neither the current image nor the goal image shows the wall.

SenSa used a CPU-based visual controller to complete **50 of 50 transfers (100%)** with **zero wall hits**. The controller plans a detour for this obstacle family and uses visual feedback to correct the cube’s placement.

**[Run your own experiment](CLIENT.md)** · Edit the evaluation loop, select tasks and call SenSa from your computer. Sign in with GitHub CLI for automatic session requests. Your simulator scores the actions and saves your videos, plots and timing records.

**[Verify your session offline](CLIENT.md#verify-your-session-offline)** · Check the service signature and replay the recorded actions in your own simulator. Compare the locally measured outcome and the reconstructed observations with the session record.

**[Additional PreplayWM results](panels/README.md)** · Twelve panels across four environments, including this wall study, reached 600/600 goals at their stated limits. The higher-mass Cube experiment has a separate simulator comparison. [Report, Appendix A](SenSa-Invisible-Wall.pdf#page=4)

## Watch the detour

[![Task 0. The left panels show RGB inputs. The right panel reveals the invisible wall and the paths of the gripper and cube.](verification/task-0.webp)](verification/task-0.webp)

**Task 0, first success at action 81.** The controller sees the observation and the goal. The evaluator adds the overhead view for the reader. Red marks the wall, green traces the cube and gray traces the gripper. Grid spacing is 10 cm.

<details>
<summary>Task 1 · first success at action 61</summary>

[![Second cube transfer around the invisible partition](verification/task-1.webp)](verification/task-1.webp)

</details>

## Closed-loop results

The study used a single fixed SenSa controller with a calibrated cube transport adapter. Each of the 50 public tasks ran once in file order. The panel informed development. The evaluator retains the task index, simulator state, wall geometry and hit counter.

| Measure | SenSa |
|---|---:|
| Goals reached by 100 actions | **100% (50/50)** |
| Steps with wall contact | **0** |
| First successful action, median | 65.5 |
| First successful action, range | 51–92 |
| Total actions | 3,416 |

The simulator stops at the first successful step. The 100-action checkpoint and 140-action ceiling describe the same trajectories. A [GitHub-hosted replay](https://github.com/sensa-jepa/sensa-invisible-wall/actions/runs/51379253089) reproduced the first successful step on **all 50 tasks**, with zero wall hits, using the recorded commands.

[![Goal attainment by action and first success for each of the 50 fixed tasks](verification/wall-results.png)](verification/wall-results.png)

In 41 episodes, the cube moved more than 1 cm farther from the goal than its initial distance at some point. The median peak increase was 3.62 cm. The [offline reader](verification/README.md#inspect-each-trajectory) lets you inspect individual steps. This [distance measure](verification/distance.py) includes lifting and lateral movement.

<details>
<summary>Controller latency, memory and CPU package energy</summary>

| Measure | Recorded value |
|---|---:|
| Median controller call | 4.999 ms |
| 95th / 99th percentile | 11.295 / 12.831 ms |
| Controller time | 19.135 s |
| Sum of episode times | 75.908 s |
| Peak process working set | 1,517.4 MiB |
| CPU package energy | 0.3600 Wh |

The controller used an eight-core x86-64 CPU with 16 hardware threads. Episode times include reset, simulation and rendering. Package energy includes concurrent CPU activity. The [measurement table](verification/measurements.csv) provides step-level times and distances. Live network latency is measured separately.

</details>

## Published reference results

Jin et al. at the University of Southern California report the following results for **Cube · Invisible wall** in [Table 6, page 15](https://arxiv.org/pdf/2612.21260#page=15).

| Published method | Success rate | Mean contacts per episode |
|---|---:|---:|
| INTACT + Direct | 0% | 82.4 |
| LeWorldModel + Preplay, without surprise test | 0% | 25.9 |
| LeWorldModel + Preplay, with surprise test | 0% | 25.5 |

The studies share the released task panel and obstacle definition. SenSa uses a calibrated transport strategy on a known obstacle family. The reference study evaluates planners with frozen world models. Training exposure, computational budgets and planning protocols differ. The [technical report](SenSa-Invisible-Wall.pdf#page=3) describes the scope of the comparison.

## Related research

The [SenSa visual planning study](https://github.com/sensa-jepa/sensa-visual-planning) covers the four H-JEPA benchmarks, including a separate OGBench Cube task set. For the other PreplayWM conditions, see the [Push-T, Reacher, TwoRoom and Cube results](panels/README.md).

## Sources and verification

- Zihan Jin, Shawn Li, Yuehan Qin, Defu Cao and Yue Zhao (2026). [*Don't Shoot from One End: A Preplay Planner for Frozen JEPA World Models*](https://arxiv.org/abs/2612.21260).
- [Obstacle wrapper](https://github.com/Zihan-Zoe/PreplayWM/blob/9ed4ab2ad5a4ee11cbf6ea4ae3beda4a3e47ca48/preplaywm/ood_wrappers.py) · [Task release](https://huggingface.co/datasets/Zihan-Zoe/PreplayWM-OOD/tree/cd14112f9adcca4af9fe2e5caf6893c565f4214d/suites) · [Citation metadata](CITATION.cff)
- [Recount the data offline](verification/README.md#recount-the-data-offline) · [Hosted results](verification/hosted.json) · [Recreate the figure](verification/figure.py)

<details>
<summary>Cite this technical report</summary>

```bibtex
@misc{djigo2026wall,
  author = {Gary Djigo},
  title = {Visual Control Around an Invisible Wall with {SenSa} on {PreplayWM}},
  year = {2026},
  month = dec,
  howpublished = {Technical report},
  url = {https://github.com/sensa-jepa/sensa-invisible-wall}
}
```

</details>
