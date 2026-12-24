# Run your own invisible-wall experiment

Run the simulator on your computer. Inspect or edit [evaluator.py](evaluator.py), then use the [SenSa interface](sensa.py) to request one action at a time. Your evaluator measures task success, wall hits and round-trip latency. It also creates videos and plots.

**What comes from the authors?** The [50 tasks](https://huggingface.co/datasets/Zihan-Zoe/PreplayWM-OOD/blob/cd14112f9adcca4af9fe2e5caf6893c565f4214d/suites/ogbcube_2b_ood_invisible_3d_wall.json) and the [OODCubeWrapper](https://github.com/Zihan-Zoe/PreplayWM/blob/9ed4ab2ad5a4ee11cbf6ea4ae3beda4a3e47ca48/preplaywm/ood_wrappers.py) come from PreplayWM. The simulator uses the pinned [CubeEnv implementation](https://github.com/kevinghst/H-JEPA/blob/3cae9e340b2a9c8e00f2302ed1af8f9e9ab7f7c7/stable_worldmodel/envs/ogbench/cube_env.py). This repository provides the integration, experiment loop, live policy client and recording tools.

## 1. Prepare the simulator

Use Linux with Git, [GitHub CLI](https://cli.github.com/), Python 3.13 with TLS-PSK support and CPU rendering. The commands below target Ubuntu. The setup downloads CPU PyTorch, simulator dependencies and the two public PreplayWM inputs. It checks the source revision and verifies both input files by SHA-256.

```bash
git clone https://github.com/sensa-jepa/sensa-invisible-wall.git
cd sensa-invisible-wall
python3.13 -m venv .venv
source .venv/bin/activate
python -c 'import ssl; assert ssl.HAS_PSK'
sudo apt-get update
sudo apt-get install -y libosmesa6 libgl1 libgl1-mesa-dri libegl1 libegl-mesa0
export MUJOCO_GL=osmesa PYOPENGL_PLATFORM=osmesa LIBGL_ALWAYS_SOFTWARE=1
bash verification/setup.sh
```

Sign in once with `gh auth login --hostname github.com` if needed. Use a GitHub account that can comment on this repository. No invitation or operator approval is required.

## 2. Run one task

```bash
python -I -B research.py --tasks 0 --out trial-001
```

Open **`trial-001/index.html`** locally. To try several tasks or the full study panel, choose a fresh output directory.

```bash
python -I -B research.py --tasks 0 7 19 --repeat 2 --out trial-002
python -I -B research.py --all --out trial-003
```

The first command runs six episodes. The second runs the 50 fixed tasks once each in file order. Choose 1–50 distinct indices from 0 to 49 and 1–3 repetitions. The service accepts at most **150 episodes per session**, with at most 140 actions per episode. Repetitions reuse the same initial conditions. Long panels can exceed the session time limit, so use smaller groups on slow networks.

## 3. Change the experiment

- Edit `reset` and `episode` in [evaluator.py](evaluator.py) to explore alternative conditions or scoring. The pinned wrapper is in `inputs/ood_wrappers.py` after setup. Preserve the original inputs for comparisons.
- To use a custom control loop, call `with sensa.session(count) as policy`, then `policy.begin(goal)`, `policy.act(current)` for each step and `policy.finish(last_frame)` for each episode. Images must be RGB arrays of shape `(224, 224, 3)` and type `uint8`. Each action has five coordinates in [−1, 1].
- The default evaluator stops at the first native success. Compare with the published series using the original 50 tasks once each, the same reset and the 100-action checkpoint. Save your edits alongside the outputs when you change the protocol.

## 4. Read your results

| Local file | Contents |
|---|---|
| `index.html` | Episode list, videos and plots |
| `wall-*.mp4`, `wall-*.webp` | Observation, goal and overhead diagnostic with the invisible barrier drawn in red |
| `wall-*.json` | One completed episode with actions and timings, saved before the next episode |
| `actions.csv` | Five coordinates per action, controller time and round-trip time in milliseconds |
| `episodes.csv` | Task, repetition, first successful step, wall hits, final distance, elapsed time and video stem |
| `summary.json` | Goals, hits, actions and latency percentiles |
| `success.svg`, `latency.svg` | Cumulative success and stepwise median latency among episodes still running |
| `experiment.json` | Task order, declared controller digest, protocol, file digests and a fresh session nonce |

The overhead diagram uses simulator state to explain the trajectory. The controller receives only the goal and observation images. The diagram shows a top-down projection of a three-dimensional motion. Use the wrapper's hit counter to assess wall contact. Video speed is for display.

## Access and data flow

The [client](verification/access.py) posts a temporary comment in the [research queue](https://github.com/sensa-jepa/sensa-invisible-wall/issues/1). Your account, experiment type and one-time public key are visible. The client reads an encrypted reply and attempts to remove the request automatically. Public notifications may remain. Keep credentials and private information out of the thread.

The session sends the episode count and image stream through an encrypted channel over a [Cloudflare Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/). Your Python code, task indices, barrier coordinates, videos and local results stay on your machine. The service returns actions, controller timings and a declared controller identifier. Your simulator measures success independently.

The experimental service handles one session at a time. The queue allows up to one hour. Active sessions last up to 90 minutes with a 90-second idle timeout. If interrupted, retain completed recordings and request only the remaining tasks in a new directory. You can [check the published records](verification/README.md) offline without joining the queue.

## Verify your session offline

After a completed run, use the same environment and the original, unedited simulator checkout. Both commands run locally without a service connection.

```bash
python -I -B verification/reproduction.py trial-001
python -I -B verification/recheck.py trial-001
```

The first command checks the local file inventory and the [service signature](verification/evidence.py). The service signs the session request including a fresh nonce, its declared controller digest, and the hashes of the observation stream and replies. The verifier compares every action and controller time in the CSV to the signed replies in `responses.bin`. The signature identifies the service key. The executable running on the operator's machine remains an operator declaration.

The second command applies the signed actions to the public simulator. The simulator recomputes the first successful action, final distance and wall contacts using the published wrapper. It then compares the reconstructed input stream against the signed digest. A different renderer or compression library can change that digest even if the outcome agrees. The local videos, scores and round-trip times belong to the researcher. Keep the entire folder and a separate copy of the SHA-256 digest of `receipt.json` when sharing results. These checks cover new live sessions. The published study records have their own [verification procedure](verification/README.md).
