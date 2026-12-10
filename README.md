# GHG emissions from data centres in Australia (FY2020-21 to FY2024-25)

Open Earth Foundation case study: Climate Mitigation Data Engineer.

Estimates Scope 2 (location-based) and Scope 3 (limited to power losses only) emissions for Australian data centre operators
from NGER corporate data, and checks the Scope 2 estimate against what operators reported to NGER.
Method, data sources, assumptions, findings and workflow are in `docs` folder.

## Project layout
```
main.py                  run the pipeline
code/
  config.py              paths (relative to project root)
  step1_prepare_dataset.py   select data centre operators from NGER files; Scope 1 share check
  step2_emiss_inv.py         calculate Scope 2 and Scope 3 inventory
  step3_plots.py             charts by operator and year
  step4_validate.py          estimated vs reported Scope 2
data/
  0.input_data/          NGER CSVs (cvs reports already included)
  1.input_reference/     ghg_ef.csv  (emission factors already included)
  2.interim/             dc_subset.csv, scope1_share.csv (outputs created by code)
  3.processed/           emissions_inventory.csv, validation.csv, validation_summary.csv (outputs created by code)
  4.figures/             PNG charts (outputs created by code)
```

## How to run
- Requirements: Python 3.9+, `pandas`, `matplotlib`.
- Run the full pipeline from a terminal in the project folder: `python main.py`
- The console ends with a short summary of tasks completed, what was processed and where the outputs are.

- Spyder (optional): open `main.py` and run it. Paths are relative to the project folder.


## Outputs
- `data/3.processed/emissions_inventory.csv`: Scope 2 and Scope 3 estimates by operator and year.
- `data/3.processed/validation.csv`, `validation_summary.csv`: estimated vs NGER-reported Scope 2, with the gap in %.
- `data/4.figures/`: by-operator, trend and stacked-total charts (core and partial operators), plus validation charts.

## What this does
- Builds a 5-year emissions series for Australian data centre operators from NGER corporate data (Clean Energy Regulator).
- Estimates Scope 2 Emissions from these operations based on reported electricity consumption and published emission factors
- Estimates Scope 3 (electricity T&D losses) based on reported electricity consumption and published emission factors.
- Estimated Scope 2 is checked against Scope 2 reported to NGER.
- Scope 1 is not estimated as it is considered to be minimal (0.2% to 0.9% of Scope 2 for all core operators with NEXTDC for FY2024/25 the only exception at 2.2% ).


## Notes
- Estimated Scope 2 is expected to differ somewhat from NGER-reported Scope 2, because:
  - All NGER energy is treated as electricity, although it also includes a small amount of fuel (e.g. diesel).
  - NGER reports energy per company, not per state, so one emission factor is applied. Reported figures use state factors, which are higher in NSW and VIC where most data centres are.
- Scope 2 is the headline figure; Scope 3 is shown separately. Scope 3 covers the electricity supply chain only: upstream emissions from fuel extraction and transport (e.g. coal) and electricity lost in transmission and distribution. 
Other Scope 3 sources (e.g. equipment, construction, supply chain) are not included.
