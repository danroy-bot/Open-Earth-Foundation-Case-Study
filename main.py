"""Run the pipeline end to end: python main.py """

import sys
from pathlib import Path


try:
    ROOT = Path(__file__).resolve().parent
except NameError:          # Spyder cell run: use the working directory
    ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "code"))   # step modules live in code/

import pandas as pd

import step1_prepare_dataset
import step2_emiss_inv
import step3_plots
import step4_validate
from config import (BASE_DIR, SUBSET_FILE, INVENTORY_FILE, VALIDATION_FILE,
                    VALIDATION_SUMMARY_FILE, FIGURES_DIR) 





# step name -> (function, what it does, where the result is)
STEPS = {
    "step1": (step1_prepare_dataset.build_subset, "Selected data centre operators from NGER files",
              [SUBSET_FILE]),
    "step2": (step2_emiss_inv.build_inventory, "Calculated Scope 2 and Scope 3 emissions",
              [INVENTORY_FILE]),
    "step3": (step3_plots.run, "Plotted results by operator and year", [FIGURES_DIR]),
    "step4": (step4_validate.run, "Compared estimated Scope 2 with NGER-reported",
              [VALIDATION_FILE, VALIDATION_SUMMARY_FILE]),
}


def rel(p):
    return Path(p).relative_to(BASE_DIR)


def processed_note():
    """One line on what was processed, read from the inventory file."""
    if not INVENTORY_FILE.exists():
        return None
    inv = pd.read_csv(INVENTORY_FILE)
    years = sorted(inv["report_year"].unique())
    return (f"{len(inv)} operator-year rows, {inv['organisation_key'].nunique()} operators, "
            f"{years[0]} to {years[-1]}")


def main(selected=None):
    done, failed = [], None
    for name, (func, task, outputs) in STEPS.items():
        if selected and name not in selected:
            continue
        print(f"--- running: {name}")
        try:
            func()
        except Exception as e:
            failed = (name, task, e)
            print(f"!!! {name} failed: {e!r}")
            break                      # stop here: later steps need this one's output
        done.append((name, task, outputs))

    print("\n=== Summary ===")
    note = processed_note()
    if note:
        print(f"Processed: {note}")
    for name, task, outputs in done:
        print(f"[done] {name}: {task}")
        for o in outputs:
            print(f"       -> {rel(o)}")
    if failed:
        print(f"[FAILED] {failed[0]}: {failed[1]} ({failed[2]!r})")
        raise failed[2]               # re-raise so the full traceback still shows


if __name__ == "__main__":
    main(sys.argv[1:])