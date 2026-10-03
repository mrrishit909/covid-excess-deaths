"""Step 6: charts.   ./venv/bin/python charts.py -> charts/00_cover.png, 01_pooled.png, 02_scatter.png, 03_ratio.png, 04_pscores.png"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
R = HERE / "results"
INK, DIM, GRID, BG, BLUE, ORANGE, GRAY, GREEN = "#f2f2f0", "#8a8a87", "#1d1d1d", "#0b0b0b", "#3987e5", "#d95926", "#9a9a96", "#3aa876"
LIGHT = "#e8a583"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": INK,
                     "axes.edgecolor": "#3a3a3a", "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": DIM,
                     "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13,
                     "axes.titlelocation": "left", "axes.titlepad": 12})
C = pd.read_csv(R / "countries.csv"); P = pd.read_csv(R / "pooled.csv"); PS = pd.read_csv(R / "pscores.csv")
C["ex100k"] = 1e5 * C["excess_trend"] / C["population"]; C["rep100k"] = 1e5 * C["reported"] / C["population"]


def save(fig, name):
    fig.tight_layout(); fig.savefig(HERE / "charts" / name, dpi=150); plt.close(fig)


def pooled(ax):
    p = P[P["set"] == "all eligible"].set_index("year"); x = np.arange(3); w = 0.26
    for dx, col, color, label in ((-w, "reported", GRAY, "official COVID-19 deaths"), (0, "excess_trend", ORANGE, "excess deaths (trend baseline)"), (w, "excess_mean", LIGHT, "excess deaths (mean baseline)")):
        v = p[col].to_numpy() / 1e6; ax.bar(x + dx, v, width=w * 0.92, color=color, label=label)
        for xi, vi in zip(x + dx, v):
            ax.text(xi, vi + 0.06, f"{vi:.2f}", ha="center", color=INK, fontsize=9)
    ax.set_xticks(x); ax.set_xticklabels([f"{y}\n{int(p.loc[y, 'countries'])} countries" for y in p.index]); ax.set_ylabel("million deaths"); ax.grid(axis="x", visible=False); ax.set_ylim(0, 6.2)
    ax.legend(frameon=False, labelcolor=INK, fontsize=9, loc="upper left"); ax.set_title("Excess deaths against the official COVID-19 count")


def scatter(axes, years=(2020, 2021)):
    lab = {2020: {"BLR": (-6, 8), "RUS": (4, 8), "MEX": (6, 4), "USA": (6, -4), "BRA": (6, -4), "JPN": (6, -4)}, 2021: {"BLR": (6, -2), "BGR": (-26, 6), "RUS": (6, 0), "CUB": (6, 0), "PHL": (6, 0), "SWE": (6, -10), "USA": (6, -10), "BRA": (-26, 6), "EGY": (6, -2)}}
    for ax, y in zip(axes, years):
        t = C[(C["year"] == y)].dropna(subset=["population"]); m = 700
        ax.plot([0, m], [0, m], color=DIM, linestyle="--", linewidth=1); ax.axhline(0, color="#3a3a3a", linewidth=1)
        ax.scatter(t["rep100k"], t["ex100k"], s=26, color=BLUE, alpha=0.8, linewidths=0, zorder=3)
        for _, r in t[t["iso3c"].isin(lab[y])].iterrows():
            ax.annotate(r["iso3c"], (r["rep100k"], r["ex100k"]), xytext=lab[y][r["iso3c"]], textcoords="offset points", color=INK, fontsize=8)
        ax.set_xlim(-10, m); ax.set_ylim(-80, 640); ax.set_xlabel("official COVID-19 deaths per 100,000"); ax.set_title(str(y))
    axes[0].set_ylabel("excess deaths per 100,000")
    axes[1].text(520, 470, "excess = official", color=DIM, fontsize=8, rotation=0)


def ratio(ax):
    t = C[(C["year"] == 2021) & (C["reported"] >= 1000)].sort_values("ratio").reset_index(drop=True); x = np.arange(1, len(t) + 1)
    ax.axhline(1, color=ORANGE, linestyle="--", linewidth=1); ax.scatter(x, t["ratio"], s=24, color=BLUE, linewidths=0, zorder=3)
    off = {"SWE": (6, -2), "BEL": (6, 2), "FRA": (6, -2), "GBR": (6, -2), "BLR": (-4, 7), "EGY": (-8, -2), "CUB": (-8, 1), "PHL": (-8, -11)}
    for j in range(len(t)):
        r = t.iloc[j]
        if r["iso3c"] in off:
            ax.annotate(r["iso3c"], (j + 1, r["ratio"]), xytext=off[r["iso3c"]], textcoords="offset points", color=INK, fontsize=8, ha="right" if off[r["iso3c"]][0] < 0 else "left", va="center")
    ax.set_yscale("log"); ax.set_yticks([0.3, 0.5, 1, 2, 5, 10]); ax.set_yticklabels(["0.3", "0.5", "1", "2", "5", "10"]); ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.text(len(t) * 0.02, 1.12, "excess = official count", color=ORANGE, fontsize=8); ax.set_xlabel(f"the {len(t)} countries with at least 1,000 official deaths in 2021, in order of the ratio"); ax.set_ylabel("excess ÷ official deaths (log scale)")
    ax.set_title("2021: how many times the official count the excess was"); ax.set_xlim(0, len(t) + 2); ax.grid(axis="x", visible=False)


def pscores(ax):
    for r, (_, q) in enumerate(PS.iterrows()):
        t = C[C["year"] == q["year"]]["p_score"] * 100; rng = np.random.default_rng(int(q["year"])); y = r + rng.uniform(-0.2, 0.2, len(t))
        ax.scatter(t, y, s=20, color=BLUE, alpha=0.65, linewidths=0, zorder=3)
        ax.hlines(r, q["p10"] * 100, q["p90"] * 100, color=INK, linewidth=2.2, zorder=4); ax.scatter([q["median"] * 100], [r], s=70, color=ORANGE, zorder=5)
        ax.text(q["p90"] * 100 + 3, r + 0.02, f"median +{q['median'] * 100:.1f}%", color=ORANGE, fontsize=9, va="center")
    ax.axvline(0, color=DIM, linewidth=1); ax.set_yticks(range(3)); ax.set_yticklabels([f"{int(y)}\n{int(n)} countries" for y, n in zip(PS["year"], PS["countries"])]); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
    ax.set_xlabel("excess deaths as % of expected deaths (the line spans the 10th to 90th percentile)"); ax.set_title("Excess as a share of expected deaths, one dot per country"); ax.set_xlim(-25, 105)


def main():
    (HERE / "charts").mkdir(exist_ok=True)
    fig = plt.figure(figsize=(14, 8)); g = fig.add_gridspec(1, 2, width_ratios=[1.15, 1]); a = fig.add_subplot(g[0]); b = fig.add_subplot(g[1]); pooled(a)
    s2 = C[C["year"] == 2021].dropna(subset=["population"]); m = 700; b.plot([0, m], [0, m], color=DIM, linestyle="--", linewidth=1); b.axhline(0, color="#3a3a3a", linewidth=1); b.scatter(s2["rep100k"], s2["ex100k"], s=30, color=BLUE, alpha=0.8, linewidths=0, zorder=3)
    for _, r in s2[s2["iso3c"].isin(["BLR", "BGR", "RUS", "CUB", "PHL", "SWE", "USA"])].iterrows():
        b.annotate(r["iso3c"], (r["rep100k"], r["ex100k"]), xytext=(6, -2), textcoords="offset points", color=INK, fontsize=10)
    b.set_xlim(-10, m); b.set_ylim(-80, 640); b.set_xlabel("official COVID-19 deaths per 100,000, 2021"); b.set_ylabel("excess deaths per 100,000, 2021"); b.set_title("Each dot is a country; the dashed line is excess = official")
    for ax in (a, b):
        ax.title.set_fontsize(15)
    fig.suptitle("How many more people died than the official COVID-19 count says? About 1.6 to 1.8 times as many", x=0.01, ha="left", fontsize=20, color=INK, y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(HERE / "charts" / "00_cover.png", dpi=100); plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 3.9)); pooled(ax); save(fig, "01_pooled.png")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True); scatter(axes); save(fig, "02_scatter.png")
    fig, ax = plt.subplots(figsize=(10, 3.9)); ratio(ax); save(fig, "03_ratio.png")
    fig, ax = plt.subplots(figsize=(10, 3.6)); pscores(ax); save(fig, "04_pscores.png")


if __name__ == "__main__":
    main()
