"""Generate README figures from the system design and saved EEG retrieval results."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path("docs/figures")
REPORT = Path("results/eeg_retrieval.json")
NAVY = "#183449"
TEAL = "#147d83"
BLUE = "#3d638c"
GRAY = "#778897"
PALE = "#f1f5f8"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                     "text.color": NAVY, "axes.labelcolor": NAVY, "svg.fonttype": "none"})


def architecture():
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.set(xlim=(0, 10), ylim=(0, 5.5))
    ax.axis("off")
    def box(x, y, w, h, title, detail="", color=NAVY, fill=PALE):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.035,rounding_size=.09",
                                    facecolor=fill, edgecolor=color, linewidth=1.2))
        ax.text(x+w/2, y+h*(.62 if detail else .5), title, ha="center", va="center",
                fontsize=10, fontweight="bold", color=color)
        if detail:
            ax.text(x+w/2, y+h*.24, detail, ha="center", va="center", fontsize=8.5, color=NAVY)
    def arrow(a, b, color=GRAY, style="->"):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle=style, color=color, lw=1.35))
    ax.text(.25, 5.25, "Session workflow", fontsize=13, fontweight="bold")
    ax.text(7.15, 5.25, "Local memory service", fontsize=13, fontweight="bold")
    box(.3, 4.25, 2.7, .65, "Researcher brief")
    box(3.4, 4.25, 3.15, .65, "Shared recall", "one search per session", TEAL)
    arrow((3,4.57),(3.4,4.57))
    roles = ["Coordinator", "Methods\nplanner", "Analysis\ndeveloper", "Methods\nreviewer"]
    for i, role in enumerate(roles):
        box(.35+i*1.62, 2.93, 1.45, .70, role, color=BLUE)
        if i < 3:
            arrow((1.8+i*1.62,3.28),(1.97+i*1.62,3.28))
    ax.text(1.32, 3.84, "LangGraph · shared state + structured outputs", fontsize=9.5, color=BLUE)
    # Route shared recalled context into the first graph node.
    ax.plot([4.97,4.97,1.05],[4.25,4.02,4.02], color=GRAY, lw=1.35)
    arrow((1.05,4.02),(1.05,3.65))
    box(3.63, 1.90, 2.9, .63, "Optional revised sketch", color=BLUE)
    arrow((5.94,2.93),(5.94,2.53))
    ax.text(3.66, 2.72, "if reviewer requests a correction", fontsize=8, color=GRAY)
    box(.3, .48, 3.1, .95, "Extract durable decisions", "source: researcher or agent")
    box(3.73, .48, 2.8, .95, "Reconcile", "save · skip · replace · block · defer", TEAL)
    arrow((3.4,.96),(3.73,.96))
    ax.plot([3.63,1.85],[2.21,2.21], color=GRAY, lw=1.35)
    arrow((1.85,2.21),(1.85,1.47))
    # The direct reviewer path and revision path join at extraction.
    ax.plot([5.2,5.2,1.85],[2.93,2.68,2.68], color=GRAY, lw=1.1, linestyle="--")
    arrow((1.85,2.68),(1.85,2.22))
    box(7.15, 4.20, 2.55, .75, "MCP client / server", "stdio subprocess", TEAL)
    box(7.15, 2.85, 2.55, .75, "FastEmbed + NumPy", "384-D cosine retrieval", TEAL)
    box(7.15, 1.5, 2.55, .75, "SQLite", "active / superseded facts", TEAL)
    arrow((6.55,4.57),(7.15,4.57),TEAL,"<->")
    arrow((8.42,4.20),(8.42,3.60),TEAL,"<->")
    arrow((8.42,2.85),(8.42,2.25),TEAL,"<->")
    ax.plot([6.53,6.85,6.85],[.95,.95,4.38],color=TEAL,lw=1.35)
    arrow((6.85,4.38),(7.15,4.38),TEAL)
    ax.text(7.1,.65,"Memory writes via MCP tools",fontsize=8.5,color=TEAL)
    fig.savefig(OUT/"architecture.png", bbox_inches="tight", pad_inches=.15, facecolor="white", dpi=180)
    plt.close(fig)


def performance():
    report = json.loads(REPORT.read_text())
    fig, ax = plt.subplots(figsize=(7.8, 3.3))
    labels = ["Top-1 accuracy", "Recall@3"]
    positions = [0, 1]
    for offset, method, label, color in [
        (-.17, "semantic", "Semantic (BGE-small)", TEAL),
        (.17, "keyword", "Keyword overlap", GRAY),
    ]:
        result = report["summary"][method]
        counts = [result["top1"], result["recall_at_3"]]
        values = [100*c/result["queries"] for c in counts]
        bars = ax.barh([i+offset for i in positions], values, height=.28, color=color, label=label)
        for bar, count, value in zip(bars, counts, values):
            ax.text(value+1.3, bar.get_y()+bar.get_height()/2,
                    f"{count}/{result['queries']} ({value:.1f}%)", va="center", fontsize=10)
    ax.set_yticks(positions, labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 122)
    ax.set_xticks([0, 25, 50, 75, 100], [f"{i}%" for i in [0,25,50,75,100]])
    ax.grid(axis="x", alpha=.18)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
    ax.legend(loc="lower left", bbox_to_anchor=(0,1.02), ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(OUT/"retrieval.png", bbox_inches="tight", pad_inches=.15, facecolor="white", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    architecture()
    performance()
