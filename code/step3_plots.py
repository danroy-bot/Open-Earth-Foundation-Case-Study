"""Step 3: plot the inventory by operator and year.

Input : data/processed/emissions_inventory.csv (from step2)
Output: outputs/figures/*.png

Note - 
Core operators (where the entire business is relevant to Data Centre operations) and partial operators are plotted separately.
"""

# %% Imports
import matplotlib.pyplot as plt
import pandas as pd

from config import INVENTORY_FILE, FIGURES_DIR

# %% Settings
INK = "#191919"              # text
INK_SOFT = "#666666"         # secondary text, axes
GRID = "#e6e6e6"


# Core operators: validated set (adjacent CVD and normal-vision separation pass).
COLOURS = {
    "NEXTDC": "#0b6e99",
    "AirTrunk": "#e4572e",
    "CDC": "#2a9d8f",
    "Equinix": "#e0a800",
    "Global_Switch": "#c9184a",
    "HMC": "#9b5de5",
    "Digital_Australia": "#5a8f29",
}
# Partial operators = whole-of-business NGER totals (include non-DC activity).
# Greys on purpose, so they are never read as pure data centre emissions.
PARTIAL_COLOURS = {
    "Amazon": "#4d5663",
    "Fujitsu": "#7f8a99",
    "Telstra": "#a9b1bd",
}
FALLBACK = "#9c9c9c"
SCOPE3_ALPHA = 0.35


# %% Functions
def colour_of(op):
    return COLOURS.get(op) or PARTIAL_COLOURS.get(op, FALLBACK)


def load_plot_data(path=INVENTORY_FILE):
    inv = pd.read_csv(path)
    d = (inv.groupby(["organisation_key", "report_year", "dc_relevant"], as_index=False)
            .agg(scope2_kt=("scope2_est_tco2e", lambda s: s.sum() / 1000),
                 scope3_kt=("scope3_est_tco2e", lambda s: s.sum() / 1000),
                 electricity_gwh=("electricity_kwh", lambda s: s.sum() / 1e6)))
    return d


def _style(ax):
    ax.set_facecolor("white")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(INK_SOFT)
    ax.tick_params(colors=INK_SOFT, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def plot_by_operator(d, years, title, note=""):
    """One panel per operator, bars by year. Same y-scale in every panel of a figure."""
    ops = (d.groupby("organisation_key")["scope2_kt"].sum()
             .sort_values(ascending=False).index.tolist())
    n = len(ops)
    ncols = 3 if n > 4 else 2
    nrows = -(-n // ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.2 * ncols, 2.8 * nrows),
                             sharey=True, sharex=True, squeeze=False, facecolor="white")
    ymax = (d["scope2_kt"] + d["scope3_kt"]).max() * 1.15
    x = range(len(years))

    for ax, op in zip(axes.flat, ops):
        _style(ax)
        sub = d[d["organisation_key"] == op].set_index("report_year").reindex(years)
        col = colour_of(op)
        s2 = sub["scope2_kt"].fillna(0)
        s3 = sub["scope3_kt"].fillna(0)
        ax.bar(x, s2, width=0.6, color=col, edgecolor="white", linewidth=1)
        ax.bar(x, s3, width=0.6, bottom=s2, color=col, alpha=SCOPE3_ALPHA,
               hatch="///", edgecolor="white", linewidth=1)   # Scope 3 sensitivity
        for xi, v in zip(x, sub["scope2_kt"]):
            if pd.isna(v):
                ax.text(xi, ymax * 0.02, "n/r", ha="center", va="bottom",
                        fontsize=8, color=INK_SOFT)  # not reported that year
            else:
                ax.text(xi, v + s3.iloc[xi] + ymax * 0.015,
                f"{v:,.0f} + {s3.iloc[xi]:,.0f}",
                ha="center", va="bottom", fontsize=7.5, color=INK)
        ax.set_title(op.replace("_", " "), loc="left", fontsize=11, color=INK, fontweight="bold")
        ax.set_xticks(list(x))
        ax.set_xticklabels(years, fontsize=8)
        ax.set_ylim(0, ymax)
    for ax in axes.flat[n:]:
        ax.set_visible(False)
    for ax in axes[:, 0]:
        ax.set_ylabel("kt CO2-e", color=INK_SOFT, fontsize=9)

    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=INK)
    fig.text(0.01, 0.005, "Same y-scale in all panels. n/r = not reported to NGER that year. "
             "Labels = Scope 2 + Scope 3 (kt). " + note, fontsize=8, color=INK_SOFT)
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    return fig


def plot_trends(d, years, title):
    """All operators in d on one axis, one line each, direct end labels."""
    fig, ax = plt.subplots(figsize=(8, 4.5), facecolor="white")
    _style(ax)
    last = {}
    for op, sub in d.groupby("organisation_key"):
        sub = sub.set_index("report_year").reindex(years)
        col = colour_of(op)
        ax.plot(years, sub["scope2_kt"], color=col, linewidth=2, marker="o", markersize=5,
                markeredgecolor="white", markeredgewidth=1.5)
        valid = sub["scope2_kt"].dropna()
        if len(valid):
            last[op] = (years.index(valid.index[-1]), valid.iloc[-1])
    # end labels, nudged apart if close
    placed = []
    gap = ax.get_ylim()[1] * 0.045
    for op, (xi, v) in sorted(last.items(), key=lambda kv: kv[1][1]):
        y = v
        if placed and y - placed[-1] < gap:
            y = placed[-1] + gap
        placed.append(y)
        ax.text(xi + 0.08, y, op.replace("_", " "), va="center",
                fontsize=9, color=INK)
    ax.set_xlim(-0.2, len(years) - 1 + 1.1)
    ax.set_ylabel("Scope 2 (kt CO2-e)", color=INK_SOFT, fontsize=9)
    ax.set_title(title, loc="left", fontsize=12, color=INK)
    fig.tight_layout()
    return fig


def plot_total(d, years, title):
    """Stacked Scope 2 by operator for one group of operators."""
    fig, ax = plt.subplots(figsize=(7.5, 4.8), facecolor="white")
    _style(ax)
    piv = (d.pivot(index="report_year", columns="organisation_key", values="scope2_kt")
             .reindex(years).fillna(0))
    known = list(COLOURS) + list(PARTIAL_COLOURS)
    order = [c for c in known if c in piv.columns] + [c for c in piv.columns if c not in known]
    bottom = pd.Series(0.0, index=piv.index)
    for op in order:
        ax.bar(years, piv[op], bottom=bottom, color=colour_of(op), width=0.6,
               edgecolor="white", linewidth=2, label=op.replace("_", " "))
        bottom += piv[op]
    top = bottom.max()
    for xi, yr in enumerate(years):
        ax.text(xi, bottom[yr] + top * 0.01, f"{bottom[yr]:,.0f}", ha="center",
                va="bottom", fontsize=9, color=INK)
    ax.set_ylim(0, top * 1.15)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK_SOFT, loc="center left",
              bbox_to_anchor=(1.01, 0.5))
    ax.set_ylabel("kt CO2-e", color=INK_SOFT, fontsize=9)
    ax.set_title(title, loc="left", fontsize=12, color=INK)
    fig.tight_layout()
    return fig


def run():
    d = load_plot_data()
    years = sorted(d["report_year"].unique())
    core = d[d["dc_relevant"] == "core"]
    part = d[d["dc_relevant"] != "core"]
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    figs = {
        "core_by_operator.png": plot_by_operator(
            core, years, "Core data centre operators: Scope 2 by year (solid) + Scope 3 sensitivity (hatched)"),
        "core_trends.png": plot_trends(core, years, "Core operators: estimated Scope 2"),
        "core_total_stacked.png": plot_total(core, years, "Core operators: estimated Scope 2 total"),
    }
    if len(part):  # whole-of-business totals, kept apart from core
        note = "Whole-of-business totals, not comparable with core."
        figs["partial_by_operator.png"] = plot_by_operator(
            part, years, "Partial operators: Scope 2 by year (solid) + Scope 3 sensitivity (hatched)", note=note)
        figs["partial_trends.png"] = plot_trends(
            part, years, "Partial operators: estimated Scope 2 (whole-of-business)")
        figs["partial_total_stacked.png"] = plot_total(
            part, years, "Partial operators: estimated Scope 2 total (whole-of-business)")

    for name, fig in figs.items():
        fig.savefig(FIGURES_DIR / name, dpi=200, facecolor="white")
    return d, figs


# %% Run
if __name__ == "__main__":
    d, figs = run()
    print(d.round(1))