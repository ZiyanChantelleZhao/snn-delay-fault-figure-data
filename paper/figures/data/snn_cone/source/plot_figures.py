"""Figures for the fault-cone paper. Data: ../data/*.csv from experiments/derive_snn_cone.py."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
import numpy as np

HERE = Path(__file__).resolve().parent
DATA, EXP = HERE.parent / "data", HERE.parent / "exports"
ROOT_RES = HERE.parents[4]
plt.style.use(HERE / "pgy_paper.mplstyle")
plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7,
                     "ytick.labelsize": 7, "mathtext.fontset": "dejavusans"})
BLUE, ORANGE, GREEN, RED, PURPLE, SKY, GREY = "#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#777777"
SIZES = [8192, 32768, 131072, 524288, 1048576, 2097152, 4194304]
SIZE_COLORS = dict(zip(SIZES, ["#9ecae1", "#6baed6", "#4292c6", "#2171b5", "#08519c", "#08306b", "#000000"]))
import json
NUM = json.loads((DATA / "numbers.json").read_text())
BAND = tuple(NUM.get("window", {}).get("band", [0.0014, 0.19]))
POLICY = NUM.get("window", {}).get("policy", {})
LABEL = {8192: "8k", 32768: "32k", 131072: "131k", 524288: "524k", 1048576: "1M", 2097152: "2M", 4194304: "4M"}


def read(name):
    with open(DATA / name) as f:
        return list(csv.DictReader(f))


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(EXP / f"{name}.{ext}")
    plt.close(fig)


# ---------------- Fig. 1: mechanism ----------------
def fig_mechanism():
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.16, 2.6), gridspec_kw={"width_ratios": [1.3, 1]})
    d = 1.0
    hops = [("source $i_f$", 1), ("1 hop ($\\approx K$)", 2), ("2 hops", 3), ("$\\geq$3 hops", 4)]
    a.add_patch(Rectangle((0, 0.45), 5 * d, 4.1, color="#EAF2FA", lw=0, zorder=0))
    for h, (name, y) in enumerate(hops):
        a.add_patch(Rectangle((h * d, y - 0.36), 6 - h * d, 0.72, color=[RED, ORANGE, "#F3C26B", "#F8DFAE"][h], lw=0))
        a.text(-0.12, y, name, ha="right", va="center", fontsize=7)
    for k in range(7):
        a.axvline(k * d, color=GREY, lw=0.4, ls=":", zorder=0)
    a.add_patch(Rectangle((0, 0.45), d, 4.1, fill=False, ec=BLUE, lw=1.4, ls="--"))
    a.annotate("", xy=(0, 0.2), xytext=(5 * d, 0.2), arrowprops=dict(arrowstyle="<->", lw=0.8, color=BLUE))
    a.text(2.5 * d, 0.05, "retention window $W$ (queue + snapshots)", ha="center", va="bottom", fontsize=7, color=BLUE)
    for x, lab, col in [(d, "A: in-tile repair", BLUE), (3.2 * d, "B: cone repair", PURPLE)]:
        a.plot([x, x], [0.45, 4.75], color=col, lw=1.6)
        a.text(x + 0.06, 4.8, lab, color=col, fontsize=6.5, va="top")
    a.set_xlim(-0.05, 6); a.set_ylim(-0.25, 5.25); a.invert_yaxis()
    a.set_yticks([]); a.set_xticks([k * d for k in range(7)])
    a.set_xticklabels(["$c{=}t_f$"] + [f"$+{k}d$" for k in range(1, 7)])
    a.spines[["left", "right", "top"]].set_visible(False)
    a.set_title("(a) Delay-quantized fault cone and alarms", loc="left", fontsize=8)
    b.set_xlim(0, 10); b.set_ylim(0, 6.3); b.axis("off")
    b.set_title("(b) History kept by the simulator", loc="left", fontsize=8)
    for k in range(10):
        b.add_patch(Rectangle((k, 3.9), 1, 0.75, fc="#DDEEF8" if k < 7 else "#FCE6DC", ec="#333333", lw=0.6))
    b.text(3.5, 4.85, "retained arrivals $[a{-}W, a)$", ha="center", fontsize=6.8, color=BLUE)
    b.text(8.5, 4.85, "in flight $[a, a{+}d)$", ha="center", fontsize=6.8, color=RED)
    b.text(5, 3.55, "delay queue, $W{+}d$ slots", ha="center", fontsize=6.8)
    for k in range(4):
        b.add_patch(Rectangle((k * 1.75, 5.45), 1.55, 0.6, fc="#FFF8CC", ec="#8A7A00", lw=0.6))
    b.text(7.3, 5.75, "tile snapshots", va="center", fontsize=6.8)
    lines = ["A: re-run $i_f$ from its snapshot with its retained",
             "    arrivals; add $\\pm w_e$ to in-flight slots",
             "B: recompute the cone; joining neurons catch up",
             "    from the snapshot; write corrections back",
             "Replay: restore the snapshot, rerun all neurons"]
    for k, t in enumerate(lines):
        b.text(0, 2.75 - 0.52 * k, t, fontsize=6.8, va="center")
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig_mechanism")


# ---------------- Fig. 2: cones ----------------
def fig_cone():
    R = read("cone_median.csv")
    by = defaultdict(list)
    for r in R:
        by[(r["net"], int(r["delay"]))].append(r)
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.16, 2.3), gridspec_kw={"width_ratios": [1.25, 1, 1]})
    for n in [8192, 32768, 131072, 524288, 1048576, 2097152, 4194304]:
        rs = by[(str(n), 15)]
        if not rs:
            continue
        x = np.array([int(r["step"]) for r in rs]) / 15
        y = np.array([float(r["state_div_median"]) for r in rs])
        m = x <= 8
        a.step(x[m], y[m], where="post", color=SIZE_COLORS[n], label=f"$N$={LABEL[n]}")
    rs = by[("s1", 15)]
    x = np.array([int(r["step"]) for r in rs]) / 15
    a.step(x[x <= 8], np.array([float(r["state_div_median"]) for r in rs])[x <= 8], where="post",
           color=RED, ls="--", label="S1 (Spice)")
    a.set_yscale("log"); a.set_xlim(0, 8); a.set_ylim(0.7, 3e9)
    a.set_xlabel("steps after fault / delay $d$"); a.set_ylabel("neurons with diverged state")
    a.legend(ncol=4, loc="upper left", handlelength=1.0, columnspacing=0.5, handletextpad=0.3, fontsize=5.6, borderaxespad=0.3)
    a.set_title("(a) Cone size, $d=15$", loc="left", fontsize=8)
    for D, col in [(5, GREEN), (15, BLUE), (30, PURPLE)]:
        rs = by[("32768", D)]
        x = np.array([int(r["step"]) for r in rs]); y = np.array([float(r["state_div_median"]) for r in rs])
        m = x <= 75
        b.step(x[m], y[m], where="post", color=col, label=f"$d$={D}")
        b.axvline(D + 1, color=col, lw=0.6, ls=":")
    hp_ = ROOT_RES / "outputs/2026-10-21_snn_detect_v5/results/cone_h_n32768/cone.csv"
    if hp_.exists():
        by_s = defaultdict(list)
        for r in csv.DictReader(open(hp_)):
            by_s[int(r["step"])].append(int(r["state_div"]))
        xs = sorted(by_s); ys = [float(np.median(by_s[k])) for k in xs]
        b.step(xs, ys, where="post", color=ORANGE, ls="--", label="$d_e\\in[5,25]$")
    b.set_yscale("log"); b.set_xlim(0, 75); b.set_ylim(0.7, 2e6)
    b.set_xlabel("steps after fault"); b.set_ylabel("neurons with diverged state")
    b.legend(loc="upper left", ncol=2, fontsize=6.3, handlelength=1.2, columnspacing=0.8); b.set_title("(b) Onset at $d_{\\min}$", loc="left", fontsize=8)
    for n in SIZES:
        rs = by[(str(n), 15)]
        x = np.array([int(r["step"]) for r in rs]) / 15
        y = np.array([float(r["state_div_median"]) for r in rs]) / n * 100
        c.step(x[x <= 8], y[x <= 8], where="post", color=SIZE_COLORS[n], label=LABEL[n])
    rs = by[("s1", 15)]
    x = np.array([int(r["step"]) for r in rs]) / 15
    c.step(x[x <= 8], (np.array([float(r["state_div_median"]) for r in rs]) / 4096 * 100)[x <= 8], where="post", color=RED, ls="--", label="S1")
    c.set_xlim(0, 8); c.set_ylim(0, 135); c.set_yticks([0, 20, 40, 60, 80, 100])
    c.legend(ncol=4, loc="upper left", handlelength=1.0, columnspacing=0.5, handletextpad=0.3, fontsize=5.6, borderaxespad=0.3)
    c.set_xlabel("steps after fault / delay $d$"); c.set_ylabel("diverged neurons (% of $N$)")
    c.set_title("(c) Share of the network", loc="left", fontsize=8)
    fig.tight_layout(w_pad=0.8)
    save(fig, "fig_cone")


# ---------------- Fig. 4: scale (retention-window engine; delay sweep from the d-window engine) ----------------
def fig_scale():
    WL = read("window_latency.csv")
    S = read("scale.csv")
    uni = sorted([r for r in WL if r["dmin"] == "15" and r["net"] not in ("s1",) and not r["net"].endswith("h")],
                  key=lambda r: (int(r["n_rec"]), int(r["L_tiles"])))
    sizes = sorted({int(r["n_rec"]) for r in uni})
    def pick(L, col):
        return [float(next(r[col] for r in uni if int(r["n_rec"]) == n and int(r["L_tiles"]) == L)) for n in sizes]
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.16, 2.35), gridspec_kw={"width_ratios": [1.15, 1.15, 0.9]})
    a.plot(sizes, pick(1, "replay_ms"), "s-", color=GREY, label="replay, alarm in tile")
    a.plot(sizes, pick(2, "repair_ms"), "^-", color=PURPLE, label="cone repair, alarm at $2d$")
    a.plot(sizes, pick(1, "repair_ms"), "o-", color=BLUE, label="in-tile repair")
    if (DATA / "genn.csv").exists():
        best = defaultdict(lambda: 1e9)
        for r in read("genn.csv"):
            best[int(r["n_rec"])] = min(best[int(r["n_rec"])], float(r["ms_per_step"]))
        gn = sorted(best)
        a.plot(gn, [15 * best[k] for k in gn], ":", color="#333333", lw=1.0, label="GeNN 4.9, one tile")
    a.set_xscale("log", base=2); a.set_yscale("log")
    a.set_xticks(sizes); a.set_xticklabels([LABEL[k] if k not in (524288, 2097152) else "" for k in sizes], fontsize=6.5)
    a.set_xlabel("recurrent neurons $N$"); a.set_ylabel("alarm $\\rightarrow$ exact state (ms)")
    a.set_ylim(0.008, 4000); a.legend(loc="upper left", fontsize=6.0); a.set_title("(a) Recovery time, $d=15$", loc="left", fontsize=8)
    xr, lo_, hi_ = sizes[-1] * 1.5, pick(1, "repair_ms")[-1], pick(1, "replay_ms")[-1]
    a.annotate("", xy=(xr, lo_), xytext=(xr, hi_), arrowprops=dict(arrowstyle="<->", lw=0.8, color="#333333", shrinkA=0, shrinkB=0))
    a.text(xr / 1.15, 0.065, f"{pick(1, 'ratio')[-1]:,.0f}$\\times$", ha="right", va="center", fontsize=6.8, fontweight="bold")
    a.set_xlim(sizes[0] / 1.4, sizes[-1] * 1.9)
    b.plot(sizes, pick(1, "ratio"), "o-", color=BLUE, label="$d=15$")
    SW = NUM["detect"]["sweep"]
    for D, col, mk in [(5, GREEN, "D"), (30, PURPLE, "v")]:
        b.plot(sizes, [SW[f"e15_d{D}_n{n}"]["ratio"] for n in sizes], marker=mk, color=col, label=f"$d={D}$")
    b.plot(sizes, [SW[f"e15h_n{n}"]["ratio"] for n in sizes], "P--", color=ORANGE, label="$d_e\\in[5,25]$")
    s1 = next(r for r in WL if r["net"] == "s1" and r["L_tiles"] == "1")
    b.plot([4096], [float(s1["ratio"])], "*", color=RED, ms=8, label="S1")
    b.set_xscale("log", base=2); b.set_yscale("log")
    b.set_xticks([4096] + sizes); b.set_xticklabels(["S1"] + [LABEL[k] if k not in (524288, 2097152) else "" for k in sizes], fontsize=6.5)
    b.set_xlabel("recurrent neurons $N$"); b.set_ylabel("replay time / repair time")
    hd, lb = b.get_legend_handles_labels(); order = [1, 0, 2, 3, 4]
    b.legend([hd[i] for i in order], [lb[i] for i in order], loc="upper left", fontsize=6.3); b.set_title("(b) In-tile repair speedup", loc="left", fontsize=8)
    M = read("window_multi.csv")
    for key, lab, col, mk in [("s1", "S1", RED, "*"), ("1048576", "1M", BLUE, "o"), ("131072h", "131k, $d_e\\in[5,25]$", ORANGE, "P"),
                              ("1048576h", "1M, $d_e\\in[5,25]$", "#8c510a", "X")]:
        rr = sorted([r for r in M if r["net"] == key], key=lambda r: int(r["faults"]))
        if rr:
            c.plot([int(r["faults"]) for r in rr], [float(r["repair_ms"]) * 1000 for r in rr], marker=mk, color=col, label=lab)
    c.set_xscale("log", base=2); c.set_ylim(0, 50); c.set_xticks([1, 4, 16, 64, 256]); c.set_xticklabels(["1", "4", "16", "64", "256"])
    c.set_xlabel("faults in one tile"); c.set_ylabel("in-tile repair ($\\mu$s)")
    c.legend(loc="upper left", fontsize=6.0); c.set_title("(c) Many faults at once", loc="left", fontsize=8)
    fig.tight_layout(w_pad=0.8)
    save(fig, "fig_scale")


# ---------------- Fig. 5: late alarms ----------------
def fig_latency():
    WL = read("window_latency.csv")
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.16, 2.45), gridspec_kw={"width_ratios": [1.1, 1.1, 0.9]})
    for n in SIZES:
        rr = sorted([r for r in WL if r["n_rec"] == str(n) and r["dmin"] == "15" and r["net"] == str(n)], key=lambda r: int(r["L_tiles"]))
        a.plot([int(r["L_tiles"]) for r in rr], [float(r["ratio"]) for r in rr], "o-", ms=3, color=SIZE_COLORS[n], label=LABEL[n])
        q = [r for r in rr if r["mean_cone_frac"]]
        b.plot([float(r["mean_cone_frac"]) * 100 for r in q], [float(r["ratio"]) for r in q], "o", ms=4, color=SIZE_COLORS[n], label=LABEL[n])
    rr = sorted([r for r in WL if r["net"] == "s1"], key=lambda r: int(r["L_tiles"]))
    a.plot([int(r["L_tiles"]) for r in rr], [float(r["ratio"]) for r in rr], "s--", ms=3, color=RED, label="S1")
    b.plot([float(r["mean_cone_frac"]) * 100 for r in rr if r["mean_cone_frac"]], [float(r["ratio"]) for r in rr if r["mean_cone_frac"]], "s", ms=4, color=RED, label="S1")
    for ax in (a, b, c):
        ax.axhline(1, color="#333333", lw=0.7); ax.set_yscale("log")
    a.set_ylabel("replay time / repair time")
    a.set_xscale("log", base=2); a.set_xticks([1, 2, 4, 8, 16, 25]); a.set_xticklabels(["1", "2", "4", "8", "16", "25"])
    a.set_xlabel("alarm latency (delays)")
    a.legend(ncol=2, title="$N$", loc="upper right", handlelength=1.2, columnspacing=0.5, title_fontsize=6.5, fontsize=6.3)
    a.set_title("(a) By alarm latency, $d=15$", loc="left", fontsize=8)
    lo, hi = BAND
    b.set_xscale("log"); b.set_xlim(1e-5, 1000)
    b.axvspan(1e-5, lo * 100, color="#E3EEF7", lw=0, zorder=0)
    b.axvspan(lo * 100, hi * 100, color="#EEEEEE", lw=0, zorder=0)
    b.axvspan(hi * 100, 1000, color="#FBE9DF", lw=0, zorder=0)
    b.text(2e-5, 0.16, "repair faster in\nevery configuration", fontsize=6.3, color=BLUE, va="bottom")
    b.text(700, 150, "replay\nfaster", fontsize=6.3, color=RED, ha="right", va="top")
    rule = POLICY.get("0.02", {})
    b.axvline(2, color="#333333", lw=0.8, ls="--")
    b.text(1.6, 4000, f"repair if < 2%:\nbest in {rule.get('optimal')}/{rule.get('n')}", fontsize=6.0, ha="right", va="top")
    b.set_ylim(0.1, 3e5)
    b.legend(ncol=4, loc="upper left", handlelength=0.8, columnspacing=0.5, handletextpad=0.2, fontsize=5.6, borderaxespad=0.3)
    b.set_xlabel("mean cone before alarm (% of $N$)")
    b.set_title("(b) By mean cone size", loc="left", fontsize=8)
    for key, lab, col, mk in [("131072h", "131k", ORANGE, "P"), ("1048576h", "1M", "#8c510a", "X")]:
        rr = sorted([r for r in WL if r["net"] == key], key=lambda r: int(r["L_tiles"]))
        c.plot([int(r["L_steps"]) for r in rr], [float(r["ratio"]) for r in rr], marker=mk, color=col, label=lab)
    c.set_xscale("log", base=2); c.set_xticks([5, 10, 20, 40, 80, 120]); c.set_xticklabels(["5", "10", "20", "40", "80", "120"])
    c.set_xlabel("alarm latency (steps)"); c.legend(title="$d_e\\in[5,25]$", title_fontsize=6.5, fontsize=6.3)
    c.set_title("(c) Heterogeneous delays", loc="left", fontsize=8)
    fig.tight_layout(w_pad=0.8)
    save(fig, "fig_latency")


# ---------------- Fig. 6: normal-path cost and what it buys ----------------
def fig_cost():
    W, O, H = NUM["window"], NUM["detect"]["overhead"], NUM["detect"]["history_h"]
    E = {r["config"]: r for r in read("detect_e2e.csv") if r["k"] == "1"}
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(7.16, 2.3), gridspec_kw={"width_ratios": [1.1, 1.1, 0.9]})
    ov = lambda n, key: W[str(n)]["overhead"][key]
    hs = lambda key: [H[str(n)][key] for n in SIZES]
    a.plot(SIZES, [ov(n, "v1_tracelog_pct") for n in SIZES], "^-", color=PURPLE, label="full trace log")
    a.plot(SIZES, [ov(n, "ckmin_per_tile_pct") for n in SIZES], "s-", color=GREY, label="checkpoint every tile")
    a.plot(SIZES, [ov(n, "snapshot_pct") for n in SIZES], "o-", color=BLUE, label="retained queue + snapshot")
    a.plot(SIZES, hs("ckmin_per_tile_pct"), "s--", color=GREY, mfc="white")
    a.plot(SIZES, hs("snapshot_pct"), "o--", color=BLUE, mfc="white")
    a.plot([], [], "--", color="#333333", label="$d_e\\in[5,25]$")
    a.set_ylabel("added time per step (%)"); a.set_ylim(0, 46)
    a.legend(loc="upper left", fontsize=6.0)
    a.set_title("(a) History for rollback", loc="left", fontsize=8)
    v = [O[f"e13_n{n}"]["verify1"] for n in SIZES]
    st5 = [b5["1"] for k, b5 in NUM["detect"]["e2e"].items() if k.endswith("_k5")]
    nst, vst, dst = sum(x["faults"] for x in st5), sum(x["located"] for x in st5), sum(x["dmr_detected"] for x in st5)
    b.plot(SIZES, v, "o-", color=BLUE, label=f"verification: compute and\nstored-state faults ({vst}/{nst})")
    b.plot(SIZES, [O[f"e13_n{n}"]["dmr"] for n in SIZES], "D-", color=GREY, label=f"duplicated update: compute\nfaults only (stored {dst}/{nst})")
    b.plot(SIZES, [O[f"e13h_n{n}"]["verify1"] for n in SIZES], "o--", color=BLUE, mfc="white")
    b.plot(SIZES, [O[f"e13h_n{n}"]["dmr"] for n in SIZES], "D--", color=GREY, mfc="white")
    b.plot([], [], "--", color="#333333", label="$d_e\\in[5,25]$")
    for n, y in zip(SIZES, v):
        if n in (131072, 4194304):
            b.text(n, y + 0.8, f"{y:.1f}%", ha="center", va="bottom", fontsize=6.3, color=BLUE)
    b.set_ylabel("added time per step (%)"); b.set_ylim(0, 46)
    b.legend(loc="upper right", fontsize=6.0)
    b.set_title("(b) Detection", loc="left", fontsize=8)
    for ax in (a, b):
        ax.set_xscale("log", base=2); ax.set_xticks(SIZES)
        ax.set_xticklabels([LABEL[k] if k not in (524288, 2097152) else "" for k in SIZES], fontsize=6.5)
        ax.set_xlabel("recurrent neurons $N$")
    ratio = lambda cfg: float(E[cfg]["replay_over_verify_plus_repair"])
    ys = [ratio(f"e14_n{n}_k0") for n in SIZES]
    yh = [ratio(f"e14h_n{n}_k0") for n in SIZES]
    c.plot(SIZES, ys, "o-", color=BLUE, label="$d=15$")
    c.plot(SIZES, yh, "o--", color=BLUE, mfc="white", label="$d_e\\in[5,25]$")
    c.plot([4096], [ratio("e14_s1_k0")], "*", color=RED, ms=8, label="S1")
    fmt = lambda y: f"{y:.0f}$\\times$" if y >= 10 else f"{y:.1f}$\\times$"
    c.text(4194304 * 1.3, ys[-1] / 1.15, fmt(ys[-1]), va="top", fontsize=6.3)
    c.text(4194304 * 1.3, yh[-1] * 1.15, fmt(yh[-1]), va="bottom", fontsize=6.3)
    c.axhline(1, color="#333333", lw=0.7)
    c.set_xscale("log", base=2); c.set_yscale("log"); c.set_ylim(0.8, 300); c.set_xlim(2800, 1.6e7)
    c.set_xticks([4096] + SIZES); c.set_xticklabels(["S1"] + [LABEL[k] if k not in (524288, 2097152) else "" for k in SIZES], fontsize=6.5)
    c.set_xlabel("recurrent neurons $N$"); c.set_ylabel("replay / (verify + repair)")
    c.legend(loc="upper left", fontsize=6.0)
    c.set_title("(c) Verify and repair vs. replay", loc="left", fontsize=8)
    fig.tight_layout(w_pad=0.8)
    save(fig, "fig_cost")


if __name__ == "__main__":
    fig_cone(); fig_scale(); fig_latency(); fig_cost()
