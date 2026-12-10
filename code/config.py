from pathlib import Path

# config.py lives in <project>/code/, so the project root is one level up
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

RAW_DIR = DATA_DIR / "0.input_data"
REFERENCE_DIR = DATA_DIR / "1.input_reference"
INTERIM_DIR = DATA_DIR / "2.interim"
PROCESSED_DIR = DATA_DIR / "3.processed"
FIGURES_DIR = DATA_DIR / "4.figures"

SUBSET_FILE = INTERIM_DIR / "dc_subset.csv"
EF_FILE = REFERENCE_DIR / "ghg_ef.csv"
INVENTORY_FILE = PROCESSED_DIR / "emissions_inventory.csv"
SUMMARY_FILE = PROCESSED_DIR / "emissions_summary.csv"
VALIDATION_FILE = PROCESSED_DIR / "validation.csv"
VALIDATION_SUMMARY_FILE = PROCESSED_DIR / "validation_summary.csv"
SCOPE1_FILE = INTERIM_DIR / "scope1_share.csv"