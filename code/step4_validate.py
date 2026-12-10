"""Step 4: validate estimated Scope 2 against Scope 2 reported to NGER.

Inputs : data/interim/dc_subset.csv           (NGER reported values, from step1)
         data/processed/emissions_inventory.csv (emissions inventory, from step2)
Outputs: data/processed/validation.csv          (one row per organisation per year)
         data/processed/validation_summary.csv (by year and dc_relevant)
         outputs/figures/validation_*.png

Estimate = NGER energy x national grid factor. Reported = what the operator gave NGER
(state-level factors, location-based).

Note - 
A gap is expected. This is a sanity check on
the method, not an error in either number.
"""

# %% Imports
import matplotlib.pyplot as plt
import pandas as pd

from config import (SUBSET_FILE, INVENTORY_FILE, VALIDATION_FILE,
                    VALIDATION_SUMMARY_FILE, FIGURES_DIR)
from step3_plots import colour_of, _style, INK, INK_SOFT

# %% Settings
TOLERANCE_PCT = 15   # flag organisation-years where |estimate vs reported| is larger than this
KEYS = ["organisation_key", "report_year", "organisation_name"]
C_EST = "#0b6e99"    # estimated
C_NGER = "#e4572e"   # reported to NGER


# %% Functions
def build_validation():
    subset = pd.read_csv(SUBSET_FILE)
    inv = pd.read_csv(INVENTORY_FILE)

    nger = (subset[KEYS + ["scope2_tco2e"]]
            .rename(columns={"scope2_tco2e": "scope2_nger_tco2e"}))
    est = inv[KEYS + ["dc_relevant", "electricity_kwh",
                      "ef_scope2_kgco2e_kwh", "scope2_est_tco2e"]]
    v = est.merge(nger, on=KEYS, how="left", validate="one_to_one")

    v["diff_tco2e"] = v["scope2_est_tco2e"] - v["scope2_nger_tco2e"]
    v["diff_pct"] = (v["scope2_est_tco2e"] / v["scope2_nger_tco2e"] - 1) * 100
    # NGER Scope 2 / MWh = factor the operator effectively used (t/MWh = kg/kWh)
    v["implied_nger_ef"] = v["scope2_nger_tco2e"] / (v["electricity_kwh"] / 1000)
    v["outside_tolerance"] = v["diff_pct"].abs() > TOLERANCE_PCT

    summary = (v.groupby(["report_year", "dc_relevant"], as_index=False)
                .agg(scope2_est_kt=("scope2_est_tco2e", lambda s: s.sum() / 1000),
                     scope2_nger_kt=("scope2_nger_tco2e", lambda s: s.sum() / 1000)))
    summary["diff_pct"] = (summary["scope2_est_kt"] / summary["scope2_nger_kt"] - 1) * 100

    VALIDATION_FILE.parent.mkdir(parents=True, exist_ok=True)
    v.to_csv(VALIDATION_FILE, index=False)
    summary.to_csv(VALIDATION_SUMMARY_FILE, index=False)
    return v, summary


def plot_totals(summary, dc_relevant="core"):
    """Estimated vs reported Scope 2, summed over operators, by year."""
    s = summary[summary["dc_relevant"] == dc_relevant].sort_values("report_year")
    years = s["report_year"].tolist()
    x = range(len(years))
    w = 0.38
    fig, ax = plt.subplots(figsize=(8, 4.5), facecolor="white")
    _style(ax)
    ax.bar([i - w / 2 for i in x], s["scope2_est_kt"], width=w, color=C_EST,
           edgecolor="white", linewidth=1, label="Estimated (energy x emission factor)")
    ax.bar([i + w / 2 for i in x], s["scope2_nger_kt"], width=w, color=C_NGER,
           edgecolor="white", linewidth=1, label="Reported to NGER")
    top = max(s["scope2_est_kt"].max(), s["scope2_nger_kt"].max())
    for i, (e, r, p) in enumerate(zip(s["scope2_est_kt"], s["scope2_nger_kt"], s["diff_pct"])):
        ax.text(i - w / 2, e + top * 0.01, f"{e:,.0f}", ha="center", va="bottom", fontsize=8, color=INK)
        ax.text(i + w / 2, r + top * 0.01, f"{r:,.0f}", ha="center", va="bottom", fontsize=8, color=INK)
        ax.text(i, top * 1.12, f"{p:+.1f}%", ha="center", va="bottom", fontsize=9, color=INK_SOFT)
    ax.set_xticks(list(x))
    ax.set_xticklabels(years)
    ax.set_ylim(0, top * 1.22)
    ax.set_ylabel("Scope 2 (kt CO2-e)", color=INK_SOFT, fontsize=9)
    ax.set_title(f"{dc_relevant.capitalize()} operators: estimated vs reported Scope 2 "
                 "(% = estimate vs reported)", loc="left", fontsize=12, color=INK)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK_SOFT, loc="upper center",
              bbox_to_anchor=(0.5, -0.1), ncol=2)
    fig.tight_layout()
    return fig


def plot_gap_by_operator(v, dc_relevant="core"):
    """% difference (estimate vs reported) per operator and year, with tolerance band."""
    d = v[v["dc_relevant"] == dc_relevant]
    years = sorted(d["report_year"].unique())
    fig, ax = plt.subplots(figsize=(8, 4.5), facecolor="white")
    _style(ax)
    ax.axhspan(-TOLERANCE_PCT, TOLERANCE_PCT, color="#e6e6e6", alpha=0.6, linewidth=0)
    ax.axhline(0, color=INK_SOFT, linewidth=0.8)
    last = {}
    for op, sub in d.groupby("organisation_key"):
        sub = sub.groupby("report_year")[["scope2_est_tco2e", "scope2_nger_tco2e"]].sum().reindex(years)
        pct = (sub["scope2_est_tco2e"] / sub["scope2_nger_tco2e"] - 1) * 100
        ax.plot(years, pct, color=colour_of(op), linewidth=2, marker="o", markersize=5,
                markeredgecolor="white", markeredgewidth=1.5)
        valid = pct.dropna()
        if len(valid):
            last[op] = (years.index(valid.index[-1]), valid.iloc[-1])
    placed, gap = [], 1.2
    for op, (xi, y0) in sorted(last.items(), key=lambda kv: kv[1][1]):
        y = y0 if not placed or y0 - placed[-1] >= gap else placed[-1] + gap
        placed.append(y)
        ax.text(xi + 0.08, y, op.replace("_", " "), va="center", fontsize=9, color=INK)
    ax.set_xlim(-0.2, len(years) - 1 + 1.1)
    ax.set_ylabel("Estimate vs reported (%)", color=INK_SOFT, fontsize=9)
    ax.set_title(f"Gap by operator (grey band = within +/-{TOLERANCE_PCT}%)",
                 loc="left", fontsize=12, color=INK)
    fig.tight_layout()
    return fig


def run():
    v, summary = build_validation()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    figs = {
        "validation_totals_core.png": plot_totals(summary, "core"),
        "validation_gap_core.png": plot_gap_by_operator(v, "core"),
    }
    for name, fig in figs.items():
        fig.savefig(FIGURES_DIR / name, dpi=200, facecolor="white")
    
    return v, summary


# %% Run
if __name__ == "__main__":
    v, summary = run()