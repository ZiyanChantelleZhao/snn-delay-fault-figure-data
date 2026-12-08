"""Plot the measured S1 fault window: population spike counts and the full recurrent raster."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

FIGURE = Path(__file__).resolve().parents[1]
DATA, EXPORTS = FIGURE / "data", FIGURE / "exports"
BLUE, ORANGE, GREY = "#0072B2", "#D55E00", "#8C8C8C"
STEPS, NREC = 384, 4096


def main():
    plt.style.use(Path(__file__).with_name("pgy_paper.mplstyle"))
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7,
                         "xtick.labelsize": 7, "ytick.labelsize": 7, "svg.hashsalt": "snn-c1-real-window"})
    with (DATA / "raster_full.csv").open() as h:
        ev = list(csv.DictReader(h))
    t = np.array([int(e["step"]) for e in ev]); y = np.array([int(e["order"]) for e in ev])
    c = np.array([e["category"] for e in ev])
    both, ffo, fo = (c == "both"), (c == "fault_free_only"), (c == "faulty_only")
    assert ffo.sum() + fo.sum() == 9623
    count = lambda m: np.bincount(t[m], minlength=STEPS)

    fig = plt.figure(figsize=(7.1, 3.5))
    g = fig.add_gridspec(2, 1, height_ratios=(1, 3.3), hspace=0.32)
    a = fig.add_subplot(g[0]); b = fig.add_subplot(g[1], sharex=a)
    a.plot(np.arange(STEPS), count(both | ffo), color=BLUE, lw=0.9, label="fault-free run")
    a.plot(np.arange(STEPS), count(both | fo), color=ORANGE, lw=0.9, label="faulty run")
    a.set_ylabel("spikes / step"); a.set_ylim(0, 70)
    a.legend(ncol=2, loc="lower right", bbox_to_anchor=(1.0, 1.0), borderaxespad=0.1, handlelength=1.6)
    a.set_title("(a) Population activity", loc="left", fontsize=8)
    a.tick_params(labelbottom=False)
    for m, col, lab in [(both, GREY, "both runs"), (ffo, BLUE, "fault-free only"),
                        (fo, ORANGE, "faulty only")]:
        b.scatter(t[m], y[m], s=0.9, c=col, marker="s", lw=0, label=lab, rasterized=True)
    b.set_xlim(0, STEPS - 1); b.set_ylim(NREC, 0)
    b.set_xlabel("steps after fault"); b.set_ylabel("recurrent neurons,\nby first changed spike")
    b.set_yticks([0, 1000, 2000, 3000, 4000])
    b.legend(loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=3, markerscale=5, borderaxespad=0.1, handletextpad=0.2, columnspacing=0.8)
    b.set_title("(b) Spikes of all 4,096 recurrent neurons", loc="left", fontsize=8)
    for ax in (a, b):
        ax.spines[["top", "right"]].set_visible(False)
    EXPORTS.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(EXPORTS / f"snn_c1_real_window.{ext}", dpi=600 if ext == "pdf" else 300,
                    bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


if __name__ == "__main__":
    main()
