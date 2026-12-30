"""Draws the report graphs from the data folder.

Run from the project folder: python analysis/make_graphs.py
"""

import csv
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
BLUE, PALE, INK, GREY, GRID = "#257de0", "#9dc8f7", "#191919", "#5c5c5c", "#e4e4e4"

NAMES = {
    "equix": "Equi-X\n7 puzzles",
    "equihash-16": "Equihash 9 MB\n20 puzzles",
    "equihash-18": "Equihash 37 MB\n3 puzzles",
    "sha256-20": "SHA-256\n20 parts",
}

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 11, "text.color": INK,
    "axes.edgecolor": GRID, "axes.labelcolor": GREY, "xtick.color": GREY, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "xtick.major.size": 0, "ytick.major.size": 0, "figure.facecolor": "white",
})


def percentile(values, p):
    """Same method as the project's checker."""
    s = sorted(values)
    x = (len(s) - 1) * p
    low = int(x)
    return s[low] + (s[min(low + 1, len(s) - 1)] - s[low]) * (x - low)


def load_waits():
    waits = {name: [] for name in NAMES}
    with open(ROOT / "data" / "phone-final.csv", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            suffix = {"sha256": row["parts"], "equihash": row["collision_bits"]}.get(row["puzzle"])
            name = f"{row['puzzle']}-{suffix}" if suffix else row["puzzle"]
            if row["status"] == "solved" and row["page_hidden"] != "true":
                waits[name].append(float(row["total_ms"]))
    return waits


def load_leads(waits):
    with open(ROOT / "data" / "attacker-speeds.csv", encoding="utf-8", newline="") as file:
        speeds = {row["puzzle"]: float(row["logins_per_second"]) for row in csv.DictReader(file)}
    return {name: speeds[name] * percentile(waits[name], 0.5) / 1000 for name in NAMES}


# White behind a label, so lines do not run through it.
CLEAR = {"facecolor": "white", "edgecolor": "none", "pad": 1.5}


def titles(fig, title, subtitle, note=None):
    fig.text(0.02, 0.965, title, fontsize=15, fontweight="bold", va="top")
    fig.text(0.02, 0.895, subtitle, fontsize=11, color=GREY, va="top")
    if note:
        fig.text(0.02, 0.02, note, fontsize=9.5, color=GREY, va="bottom")


def save(fig, name):
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)


def wait_graph(waits):
    order = sorted(NAMES, key=lambda n: percentile(waits[n], 0.95), reverse=True)
    fig, ax = plt.subplots(figsize=(9, 5.4))
    fig.subplots_adjust(left=0.17, right=0.97, top=0.75, bottom=0.17)
    rng = random.Random(1)
    for y, name in enumerate(order):
        values = waits[name]
        middle, high = percentile(values, 0.5), percentile(values, 0.95)
        ax.scatter(values, [y + rng.uniform(-0.2, 0.2) for _ in values], s=9, color=PALE, linewidths=0, zorder=2)
        ax.plot([middle, middle], [y - 0.3, y + 0.3], color=INK, lw=2.5, zorder=4, solid_capstyle="round")
        ax.scatter([high], [y], s=70, marker="D", color=BLUE, edgecolors="white", linewidths=1.5, zorder=5)
        ax.text(middle, y + 0.34, f"{middle:,.0f}", ha="center", va="bottom", fontsize=10, fontweight="bold", bbox=CLEAR, zorder=6)
        ax.text(high, y + 0.34, f"{high:,.0f}", ha="center", va="bottom", fontsize=10, bbox=CLEAR, zorder=6)
    for limit, text in ((1000, "Median target\n1,000 ms"), (2000, "p95 target\n2,000 ms")):
        ax.axvline(limit, color=GREY, lw=1.5, ls=(0, (6, 4)), zorder=1)
        ax.text(limit, len(order) - 0.28, text, ha="center", va="bottom", fontsize=9.5, color=GREY)
    ax.set(yticks=range(len(order)), yticklabels=[NAMES[n] for n in order], ylim=(-0.5, len(order) - 0.32), xlim=(0, 2350))
    ax.set_xlabel("Wait on the phone, in milliseconds")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.grid(axis="x")
    titles(fig, "Only Equi-X met both waiting targets", "300 logins for each puzzle on one phone (iQOO Z9). Each dot is one login.",
           "Black line: median.  Blue diamond: p95, meaning 95% of logins finished by then.")
    save(fig, "graph-wait.png")


def steadiness_graph(waits):
    fig, axes = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.79, bottom=0.17, hspace=0.42)
    bins = [500 + 50 * i for i in range(29)]
    for ax, name in zip(axes, ("equihash-16", "sha256-20")):
        values = waits[name]
        middle = percentile(values, 0.5)
        near = sum(abs(v / middle - 1) <= 0.1 for v in values) / len(values)
        ax.hist(values, bins=bins, weights=[1 / len(values)] * len(values), color=BLUE, rwidth=0.9)
        ax.set_title(f"{NAMES[name].replace(chr(10), ', ')}: {near:.0%} of logins within 10% of the median", loc="left", fontsize=11, fontweight="bold")
        ax.axvline(middle, color=INK, lw=1.5, ls=(0, (6, 4)))
        ax.set_ylim(0, 0.23)
        ax.text(middle + 12, 0.225, f"Median {middle:,.0f} ms", va="top", fontsize=9.5)
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.tick_params(axis="y", colors=GREY)
        ax.grid(axis="y")
    axes[1].set_xlabel("Wait on the phone, in milliseconds")
    axes[1].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    titles(fig, "With 20 small puzzles each, Equihash's wait varies less", "Share of 300 logins in each 50-millisecond step")
    save(fig, "graph-steadiness.png")


def lead_graph(leads):
    order = sorted(NAMES, key=leads.get)[::-1]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    fig.subplots_adjust(left=0.17, right=0.95, top=0.80, bottom=0.21)
    ax.set(yticks=range(len(order)), yticklabels=[NAMES[n].replace("Equi-X", "Equi-X *") for n in order], ylim=(-0.6, len(order) - 0.4), xlim=(0, 720))
    ax.invert_yaxis()
    for y, name in enumerate(order):
        ax.barh(y, leads[name], height=0.42, color=BLUE)
        ax.text(leads[name] + 8, y, f"{leads[name]:,.0f}", va="center", fontweight="bold", bbox=CLEAR)
    ax.set_xlabel("How many times faster than the phone")
    ax.grid(axis="x")
    titles(fig, "Equihash cut the laptop's lead by about 9 times", "Logins per second on one gaming laptop, divided by the phone's",
           "* Tested on the laptop's processor only. The others ran on its graphics card, with the solvers we tested.")
    save(fig, "graph-lead.png")


def tradeoff_graph(waits, leads):
    fig, ax = plt.subplots(figsize=(9, 5.8))
    fig.subplots_adjust(left=0.10, right=0.97, top=0.80, bottom=0.19)
    place = {"equix": (12, 0, "left"), "equihash-16": (12, 0, "left"), "equihash-18": (-12, 0, "right"), "sha256-20": (-12, 0, "right")}
    for name in NAMES:
        x, y = percentile(waits[name], 0.95), leads[name]
        hollow = name == "equix"
        ax.scatter([x], [y], s=130, color="white" if hollow else BLUE, edgecolors=BLUE if hollow else "white", linewidths=2, zorder=3)
        dx, dy, side = place[name]
        ax.annotate(NAMES[name].split("\n")[0] + (" *" if hollow else ""), (x, y), xytext=(dx, dy), textcoords="offset points", ha=side, va="center", fontweight="bold", bbox=CLEAR)
    ax.set(yscale="log", xlim=(1150, 1750), ylim=(40, 1000), yticks=[50, 100, 200, 500, 1000])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.minorticks_off()
    ax.tick_params(axis="y", colors=GREY)
    ax.set_xlabel("p95 wait on the phone, in milliseconds  (further left is better)")
    ax.set_ylabel("Laptop's lead over the phone, in times\n(lower is better)")
    ax.grid()
    titles(fig, "Equihash 9 MB is the best balance among the puzzles tested on the graphics card", "Bottom left is best: a short wait and a small lead for the attacker",
           "* Hollow: tested on the laptop's processor only, so its lead could be larger on a graphics card.\nThe left scale goes up by multiplying, and the bottom scale does not start at zero.")
    save(fig, "graph-tradeoff.png")


def main():
    waits = load_waits()
    leads = load_leads(waits)
    for name in NAMES:
        assert len(waits[name]) == 300, name
        print(f"{name:<12} median {percentile(waits[name], 0.5):,.0f}  p95 {percentile(waits[name], 0.95):,.0f}  lead {leads[name]:.1f}")
    wait_graph(waits)
    steadiness_graph(waits)
    lead_graph(leads)
    tradeoff_graph(waits, leads)


if __name__ == "__main__":
    main()
