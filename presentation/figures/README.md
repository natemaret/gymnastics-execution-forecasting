# Presentation figure catalog

Every figure is built by `analysis/build_presentation.py` from existing, verified
computational outputs. Each has a vector `.pdf` and a 300 dpi `.png` of the same
name. The standalone diagrams are cropped from the shared vector slide layout.
The final slide PDF also retains vector chart marks and text.

| File stem | Content | Source |
| --- | --- | --- |
| [01_history_to_forecast.pdf](01_history_to_forecast.pdf) | Four actual earlier event means and an actual pre-event quantile forecast for one beam routine | Clean routine history and saved held-out quantiles |
| [02_apparatus_counts.pdf](02_apparatus_counts.pdf) | Counts of audited beam, floor, bars, and first-vault routines | apparatus_data_summary.csv |
| [02_audit_pipeline.pdf](02_audit_pipeline.pdf) | Original women's records, audit exclusions, analytical dataset, and apparatus counts | Data audit and cleaned data |
| [03_chronological_design.pdf](03_chronological_design.pdf) | Expanding folds, fixed test model, and per-target information cutoff | Existing analysis design and event dates |
| [04_all_model_rmse.pdf](04_all_model_rmse.pdf) | All seven evaluated methods and conditional 95% athlete-cluster intervals | test_model_comparison.csv |
| [05_ablation_and_apparatus.pdf](05_ablation_and_apparatus.pdf) | Elastic-net ablations and apparatus errors on matching 0–0.88 RMSE scales | feature_ablations.csv and subgroup_performance.csv |
| [06_intervals_and_cold_starts.pdf](06_intervals_and_cold_starts.pdf) | Actual illustrative test ranges, full-test coverage/mean width, and no-history errors | Saved intervals and cold_start_performance.csv |
| [07_findings_synthesis.pdf](07_findings_synthesis.pdf) | Three quantitative conclusions and the independent-season next step | Existing numerical outputs |

`opening_history.csv` lists the plotted historical event means.
`heldout_interval_examples.csv` lists the four actual plotted test routines.
`data_provenance.json` identifies input paths, the raw-data checksum, selection
rules, and uncertainty interpretation.

Examples are selected using history and forecast values, never observed outcomes
or prediction errors. They illustrate individual forecasts; they do not estimate
population coverage. The displayed 84.2% coverage and 1.43-point mean width use
all 1,094 primary test routines. Ranges are predictive intervals, not confidence
intervals for an athlete's mean or ability. Cold starts use a separate 280-routine
cohort. Apparatus differences remain descriptive, and the selected model remains
elastic net because of forward validation.
