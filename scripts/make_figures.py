"""Draw the README charts from the logged test runs.   python -m scripts.make_figures"""
import argparse
import glob
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from eval.report import load, unit_metrics, paired_ids

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "figures")
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
COLOR = {"pipeline_memory": "#257de0", "full_context": "#f47230", "naive_memory": "#00b894", "no_memory": AXIS}
NAME = {"pipeline_memory": "Memory pipeline", "full_context": "Full history in prompts",
        "naive_memory": "Naive memory", "no_memory": "No memory"}
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
                     "font.size": 12, "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": AXIS})


def frame(title, subtitle):
    fig, ax = plt.subplots(figsize=(7, 4.6), dpi=200)
    fig.subplots_adjust(left=0.13, right=0.95, top=0.80, bottom=0.14)
    fig.text(0.03, 0.935, title, fontsize=15, fontweight="bold")
    fig.text(0.03, 0.875, subtitle, fontsize=11, color=INK2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)
    return fig, ax


def success(runs, out=OUT, prefix=""):
    ids = paired_ids(runs)
    reps = len({r["rep"] for r in runs})
    split = "held-out" if runs[0]["set"] == "test" else "development"
    fig, ax = frame("Sessions with every decision right", f"{len(ids)} {split} scenarios, {reps} runs each. Lines show 95% confidence intervals.")
    fig.subplots_adjust(left=0.30, bottom=0.08)
    order = ["no_memory", "naive_memory", "full_context", "pipeline_memory"]
    idx = np.random.default_rng(0).integers(0, len(ids), (10000, len(ids)))
    for y, m in enumerate(order):
        v = 100 * np.array([np.mean([unit_metrics(r)["session_success"] for r in runs
                                     if r["mode"] == m and r["scenario"] == i]) for i in ids])
        lo, hi = np.percentile(v[idx].mean(1), [2.5, 97.5])
        ax.barh(y, v.mean(), height=0.46, color=COLOR[m])
        if v.mean():
            ax.plot([lo, hi], [y, y], color=INK, lw=1.3, solid_capstyle="butt")
        ax.text(max(hi, v.mean()) + 2, y, f"{v.mean():.1f}%", va="center", fontweight="bold")
    ax.set_yticks(range(4), [NAME[m] for m in order], color=INK)
    ax.set_xlim(0, 116)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(True)
    fig.savefig(os.path.join(out, prefix + "session_success.png"))


def tokens(runs, out=OUT, prefix=""):
    paired_ids(runs)
    fig, ax = frame("Cumulative token use by session", "Mean per project, including the memory pipeline's own model calls")
    for m in ("no_memory", "naive_memory", "full_context", "pipeline_memory"):
        per = [[sum(s[k][d] for k in ("agent_tokens", "pipeline_tokens") for d in ("in", "out")) for s in r["sessions"]]
               for r in runs if r["mode"] == m]
        y = np.cumsum(np.mean(per, axis=0))
        x = np.arange(1, len(y) + 1)
        ax.plot(x, y, color=COLOR[m], lw=2, marker="o", ms=5, label=NAME[m])
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Session")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v/1000:.0f}k" if v else "0"))
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    fig.savefig(os.path.join(out, prefix + "cumulative_tokens.png"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="*", default=sorted(glob.glob(os.path.join(ROOT, "results", "test_*.jsonl"))))
    parser.add_argument("--out-dir", default=OUT)
    args = parser.parse_args()
    runs = load(args.paths)
    paired_ids(runs)
    prefix = "" if runs[0].get("profile", "software") == "software" else "eeg_" + runs[0]["set"] + "_"
    os.makedirs(args.out_dir, exist_ok=True)
    success(runs, args.out_dir, prefix)
    tokens(runs, args.out_dir, prefix)
    print("wrote", args.out_dir)

