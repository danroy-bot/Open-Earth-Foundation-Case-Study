"""Step 2: create emissions inventory for data centre operators

Scope 2 (location-based) is estimated from activity data:
    energy (GJ) -> kWh -> x grid emission factor (kg CO2-e/kWh) -> tonnes CO2-e

Important note - All energy consumption reported to NGER is assumed 
to be Scope 2 as Scope 1 emissions are anticipated to be minimal

Inputs : data/interim/nger_dc_subset.csv (out from step1)
         data/raw/ghg_ef.csv (grid emission factors by year and state)
Outputs: data/processed/emissions_inventory.csv (one row per organisation per year)
         
"""

# %% Imports
from pathlib import Path
from config import SUBSET_FILE, EF_FILE, PROCESSED_DIR, INVENTORY_FILE, SUMMARY_FILE
import pandas as pd

# %% Settings

KWH_PER_GJ = 1000 / 3.6  # 277.78

# Assumption: all NGER net energy is treated as electricity. NGER net energy also
# includes fuels (e.g. diesel for backup generators), but Scope 1 is small for
# these operators.

# Emission factor used for the main estimate. NGER energy is national, however 
# NSW_ACT factor is used as most DC are currently operating in this region.
EF_COLUMN = "NSW_ACT_kgco2e_kwh"


# %% Functions
def read_csv_any_encoding(path):
    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="cp1252")


def load_ef(path, column):
    """Return a DataFrame indexed by Year with columns scope2 and scope3 (kg CO2-e/kWh)."""
    ef = read_csv_any_encoding(path)
    ef.columns = [c.strip() for c in ef.columns]
    ef["Year"] = ef["Year"].astype(str).str.strip()
    ef["Scope"] = ef["Scope"].astype(str).str.strip()
    # "NE" (not estimated) and other text become NaN
    ef[column] = pd.to_numeric(ef[column], errors="coerce")

    s2 = ef[ef["Scope"] == "Scope_2"].set_index("Year")[column].rename("scope2")
    s3 = ef[ef["Scope"] == "Scope_3"].set_index("Year")[column].rename("scope3")
    return pd.concat([s2, s3], axis=1)


def build_inventory():
    subset = pd.read_csv(SUBSET_FILE)
    ef = load_ef(EF_FILE, EF_COLUMN)

    inv = subset.copy()
    inv["ef_scope2_kgco2e_kwh"] = inv["report_year"].map(ef["scope2"])
    inv["ef_scope3_kgco2e_kwh"] = inv["report_year"].map(ef["scope3"])

    missing = inv.loc[inv[["ef_scope2_kgco2e_kwh", "ef_scope3_kgco2e_kwh"]].isna().any(axis=1),
                      "report_year"].unique()
    if len(missing) > 0:
        raise ValueError(f"Missing emission factor for years: {list(missing)}")

    inv["electricity_kwh"] = inv["energy_consumed_gj"] * KWH_PER_GJ
    inv["scope2_est_tco2e"] = inv["electricity_kwh"] * inv["ef_scope2_kgco2e_kwh"] / 1000
    # Scope 3 (T&D losses + upstream fuel). Sensitivity only, not validated against NGER.
    inv["scope3_est_tco2e"] = inv["electricity_kwh"] * inv["ef_scope3_kgco2e_kwh"] / 1000
    inv["scope2_3_est_tco2e"] = inv["scope2_est_tco2e"] + inv["scope3_est_tco2e"]

    cols = ["organisation_key", "report_year", "dc_relevant", "organisation_name",
            "energy_consumed_gj", "electricity_kwh",
            "ef_scope2_kgco2e_kwh", "ef_scope3_kgco2e_kwh",
            "scope2_est_tco2e", "scope3_est_tco2e", "scope2_3_est_tco2e"]
    inv = inv[cols]

 
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    inv.to_csv(INVENTORY_FILE, index=False)
 
    return inv


# %% Run
if __name__ == "__main__":
    inv = build_inventory()
