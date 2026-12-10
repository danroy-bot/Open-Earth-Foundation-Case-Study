"""Step 1: prepare data centre operator data.

Loads the yearly NGER corporate CSVs, subsets to data centre candidates by
name keywords, assigns an organisation key and a data centre relevance tag,
and writes data/interim/dc_subset.csv for the emissions inventory step.

Notes - 
NGER = National Greenhouse Gas and Energy Reporting Scheme
"""

# %% Imports
import re
from pathlib import Path
from config import RAW_DIR, INTERIM_DIR, SUBSET_FILE, SCOPE1_FILE
import pandas as pd

# %% Settings
NAME_COL = "Organisation name"

KEYWORDS = [
    "nextdc", "airtrunk", "cdc", "canberra data", "equinix", "global switch",
    "digital realty", "digital australia", "macquarie technology",
    "macquarie telecom", "stack infrastructure", "goodman", "amazon",
    "microsoft", "google", "oracle", "ibm", "international business",
    "fujitsu", "telstra", "vocus", "iseek", "dci", "5g networks",
    "data", "datacentre", "data centre", "data center", "digital",
    "cloud", "hosting", "colocation", "server",
]

GROUP_MAP = {
    "NEXTDC LIMITED": "NEXTDC",
    "AIRTRUNK AUSTRALIA HOLDING PTY LTD": "AirTrunk",
    "CDC GROUP HOLDINGS PTY LTD": "CDC",
    "EQUINIX AUSTRALIA PTY LIMITED": "Equinix",
    "GLOBAL SWITCH AUSTRALIA PTY LIMITED": "Global_Switch",
    "GLOBAL SWITCH AUSTRALIA HOLDINGS PTY LIMITED": "Global_Switch",
    "HMC DIGITAL INFRASTRUCTURE LTD": "HMC",  
    "AMAZON CORPORATE SERVICES PTY LTD": "Amazon",
    "FUJITSU AUSTRALIA LTD": "Fujitsu",
    "TELSTRA CORPORATION LIMITED": "Telstra",
    "TELSTRA GROUP LIMITED": "Telstra",
    "DIGITAL AUSTRALIA INVESTMENT MANAGEMENT PTY LIMITED": "Digital_Australia",  
}

DC_RELEVANT = {
    "NEXTDC": "core",
    "AirTrunk": "core",
    "CDC": "core",
    "Equinix": "core",
    "Global_Switch": "core",
    "HMC": "core",
    "Amazon": "partial",
    "Fujitsu": "partial",
    "Telstra": "partial",
    "Digital_Australia": "core",
}

OUT_COLS = {
    "Organisation_Key": "organisation_key",
    "reporting_year": "report_year",
    "Total scope 1 emissions (t CO2-e)": "scope1_tco2e",
    "Total scope 2 emissions (t CO2-e)": "scope2_tco2e",
    "Net energy consumed (GJ)": "energy_consumed_gj",
    "dc_relevant": "dc_relevant",
    NAME_COL: "organisation_name",
}

NUMERIC_COLS = ["scope1_tco2e", "scope2_tco2e", "energy_consumed_gj"]


# %% Functions
def year_from_name(path):
    m = re.search(r"(20\d\d)-(\d\d)", path.name)
    if not m:
        raise ValueError(f"No year like 2024-25 in: {path.name}")
    return f"{m.group(1)}-{m.group(2)}"


def read_csv_any_encoding(path):
    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="cp1252")


def load_nger(raw_dir):
    frames = []
    for path in sorted(raw_dir.glob("*.csv")):
        df = read_csv_any_encoding(path)
        df.columns = [c.strip() for c in df.columns]
        df.insert(0, "reporting_year", year_from_name(path))
        df["source_file"] = path.name
        frames.append(df)
    if not frames:
        raise FileNotFoundError(f"No CSV files in {raw_dir}")
    return pd.concat(frames, ignore_index=True, sort=False)


def keyword_subset(df, keywords, name_col):
    pattern = "|".join(re.escape(k) for k in keywords)
    mask = df[name_col].str.contains(pattern, case=False, na=False)
    out = df[mask].copy()
    out["matched_keywords"] = out[name_col].apply(
        lambda n: ", ".join(k for k in keywords if k in str(n).lower()))
    return out


def years_reported(df, name_col, years):
    p = (df.assign(reported=1)
           .pivot_table(index=name_col, columns="reporting_year",
                        values="reported", aggfunc="max", fill_value=0)
           .reindex(columns=years, fill_value=0))
    p["n_years"] = p[years].sum(axis=1)
    return p.sort_values("n_years", ascending=False)


def add_keys(df, name_col, group_map, relevance_map):
    out = df.copy()
    out["Organisation_Key"] = out[name_col].map(group_map).fillna("UNREVIEWED")
    out["dc_relevant"] = out["Organisation_Key"].map(relevance_map).fillna("UNREVIEWED")
    return out


def tidy_subset(df, out_cols, numeric_cols):
    out = df[list(out_cols)].rename(columns=out_cols).copy()
    for c in numeric_cols:
        out[c] = pd.to_numeric(out[c].astype(str).str.replace(",", ""), errors="coerce")
    return out.sort_values(["organisation_key", "report_year"]).reset_index(drop=True)


def scope1_share(out):
    """Scope 1 as % of Scope 2 for core operators (NGER reported). Returns a tidy table."""
    core = out[out["dc_relevant"] == "core"]
    by_op = core.assign(scope1_pct_of_scope2=(core["scope1_tco2e"] / core["scope2_tco2e"] * 100).round(2))
    by_op = by_op[["report_year", "organisation_key", "scope1_tco2e", "scope2_tco2e", "scope1_pct_of_scope2"]]
    total = (core.groupby("report_year")[["scope1_tco2e", "scope2_tco2e"]].sum().reset_index()
                 .assign(organisation_key="CORE_TOTAL"))
    total["scope1_pct_of_scope2"] = (total["scope1_tco2e"] / total["scope2_tco2e"] * 100).round(2)
    return (pd.concat([by_op, total[by_op.columns]], ignore_index=True)
              .sort_values(["organisation_key", "report_year"]).reset_index(drop=True))


def build_subset():
    nger = load_nger(RAW_DIR)
    df_dc = keyword_subset(nger, KEYWORDS, NAME_COL)
    df_dc = add_keys(df_dc, NAME_COL, GROUP_MAP, DC_RELEVANT)
    out = tidy_subset(df_dc, OUT_COLS, NUMERIC_COLS)
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(SUBSET_FILE, index=False)
    scope1_share(out).to_csv(SCOPE1_FILE, index=False)
    return nger, df_dc, out

# %% Run
if __name__ == "__main__":
    nger, df_dc, out = build_subset()

    # checks
    years = sorted(nger["reporting_year"].unique())
    presence = years_reported(df_dc, NAME_COL, years)
    print(out.shape, "rows written to", SUBSET_FILE)
    print(df_dc[["Organisation_Key", "dc_relevant"]].value_counts())  # UNREVIEWED = unmapped name

    print(out[NUMERIC_COLS].isna().sum())  # should all be 0

    s1 = pd.read_csv(SCOPE1_FILE)
    print("\nScope 1 as % of Scope 2, core operators (NGER reported), written to", SCOPE1_FILE)
    print(s1[s1["organisation_key"] == "CORE_TOTAL"])
    print(s1.pivot(index="organisation_key", columns="report_year", values="scope1_pct_of_scope2"))

    presence