"""Recreate the success curve and per-task raster from the 50 public records."""

from pathlib import Path
import csv
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator

base = Path(__file__).resolve().parent
with (base.parent / "episodes.csv").open(encoding="utf8") as file:
    rows = list(csv.DictReader(file))
data = [int(row["first_step"]) for row in rows]
assert len(data) == 50
navy = "#102435"
jade = "#007d72"
rust = "#af4925"
plt.rcParams.update(
    {
        "font.size": 9,
        "text.color": navy,
        "xtick.color": navy,
        "ytick.color": navy,
        "axes.labelcolor": navy,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#c3d1d3",
        "axes.linewidth": 0.8,
        "font.family": "DejaVu Sans",
    }
)
fig, (a, b) = plt.subplots(
    1, 2, figsize=(10, 3.55), gridspec_kw={"width_ratios": [1.1, 1]}
)
fig.subplots_adjust(top=0.8, left=0.062, right=0.98, bottom=0.18, wspace=0.22)
for ax, title in [(a, "A   Cumulative goals"), (b, "B   First success by task")]:
    ax.set_title(title, loc="left", pad=19, fontsize=12, weight="bold", color=navy)
    ax.grid(axis="y", color="#e0e9ea", linewidth=0.75)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6)
x = list(range(101))
ys = [sum(t <= n for t in data) for n in x]
a.step(x, ys, where="post", color=jade, lw=2)
a.fill_between(x, ys, step="post", color=jade, alpha=0.07)
a.set(xlim=(0, 100), ylim=(0, 52), xlabel="Actions taken", yticks=range(0, 51, 10))
a.set_yticklabels([str(i) for i in range(0, 51, 10)])
a.plot([92], [50], "o", color=jade, ms=5)
a.annotate(
    "All 50 by action 92",
    xy=(92, 50),
    xytext=(24, 45),
    arrowprops={"arrowstyle": "-", "color": jade, "lw": 0.9},
    color=jade,
    fontweight="bold",
)
a.text(4, 28, "29 goals by action 70", fontsize=9, color=navy)
a.plot([70], [29], "o", color=jade, ms=4)
a.set_xlabel("Actions taken", labelpad=9)
b.set(xlim=(-1, 50), ylim=(45, 102), yticks=[50, 60, 70, 80, 90, 100])
b.xaxis.set_major_locator(FixedLocator([0, 10, 20, 30, 40, 49]))
b.set_xlabel("Task index in the published suite", labelpad=9)
b.scatter(range(50), data, s=21, c=jade, zorder=3, linewidths=0)
b.axhline(65.5, color=rust, linestyle=(0, (4, 3)), linewidth=1, zorder=1)
b.text(
    49,
    97,
    "Median 65.5 actions",
    ha="right",
    va="top",
    color=rust,
    fontweight="bold",
    bbox={"edgecolor": "none", "facecolor": "white", "alpha": 0.92, "pad": 1.4},
)
fig.savefig(base / "wall-results.png", dpi=180, facecolor="white")
plt.close(fig)
