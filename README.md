# Forecasting execution scores in elite women's artistic gymnastics

Nathaniel Maretzki · STAT GU 4241 · December 21, 2026

This completed project forecasts routine execution scores using only completed
earlier competitions on the same apparatus. It includes executed analysis,
a 10-page report, eight presentation slides, a timed script for each slide,
and numerical verification. No video or audio is included, following the user's
updated direction. Original supplied files are preserved.

## Open the final deliverables

| Deliverable | Location |
| --- | --- |
| Final report, 10 pages including references | `reports/final_report.pdf` |
| Editable report source | `reports/final_report.md` |
| Editable PowerPoint, with each slide's script in speaker notes | `presentation/presentation_slides.pptx` |
| Presentation slide PDF | `presentation/presentation_slides.pdf` |
| Script for every slide, with suggested five-minute timing | `presentation/narration_script.md` |
| Editable slide text and script source | `presentation/slides_source.json` |
| Suggested slide timing | `presentation/timing_manifest.json` |
| Presentation figures, vector PDF and 300 dpi PNG | `presentation/figures/` (see its README) |
| All eight slides previewed together | `presentation/slides_contact_sheet.png` |
| Presentation layout source and design audit | `presentation/layout_source.json`, `presentation/design_audit.json` |
| Previous text-based deck and builder | `presentation/archive/pre_visual_redesign/` |
| Redesign review | `documentation/presentation_redesign_review.md` |
| Six final figures, PNG at 300 dpi and vector PDF | `figures/01_...` through `figures/06_...` |
| Numerical result tables | `tables/*.csv` (catalog below) |
| Executed analysis code | `analysis/run_analysis.py` |
| Report and presentation builders | `analysis/build_report.py`, `analysis/build_presentation.py` |
| Verification code and results | `analysis/verify_project.py`, `documentation/verification_results.json` |
| Requirement and feedback compliance | `documentation/compliance_checklist.md` |
| Final statistical review | `documentation/final_critical_review.md` |
| Research design and decisions | `documentation/project_plan.md` |
| Source material extraction, including PDF annotation inventory | `documentation/supplied_materials_extracted.json` |
| Source data, definitions, and provenance | `data/raw/` |
| Clean data, model matrix, exclusions, and identity registry | `data/processed/` |
| Saved models, predictions, audit, environment, and frozen selection | `artifacts/` |
| Dependencies | `requirements.txt` |
| Complete portable project bundle | `submission_package.zip` |
| File inventory with sizes and checksums | `documentation/deliverable_manifest.json` |

Presentation timings are a rehearsal guide, not a measured recording. The PDF and
PowerPoint contain the same content. PowerPoint text and timeline/pipeline diagrams
are editable; statistical charts are high-resolution images generated from saved
outputs. The PDF retains vector chart marks and text. Speaker notes include the
spoken script and additional methodological detail for questions. Narrative prose
on slides 1–7 is reduced from 288 to 99 words (65.6%); data/axis labels, the repeated
footer, and the references slide are excluded from that comparison.

## Principal findings

The primary test contains 1,094 routines from 215 athletes at three September–October
2023 competitions. Three expanding time folds select elastic net before test
metrics are examined. Its test RMSE is **0.558** execution-score points and MAE is
**0.403**, versus **0.618 / 0.430** for the athlete's historical apparatus mean:
a **9.7% RMSE reduction**. The paired athlete-cluster 95% bootstrap interval for the
RMSE difference is **[-0.093, -0.031]** points, conditional on the fitted models and
these competitions.

Pooled history is competitive (RMSE 0.572). Random forest achieves 0.552 on the
test; its paired difference from elastic net has interval [-0.016, 0.003], so the
small test difference does not establish an advantage. Long-run-only elastic net
is essentially as accurate as the full history model (0.557 versus 0.558).

Beam and bars remain harder to predict than first vault. Exploratory nominal 80%
intervals cover 84.2% of test outcomes with average width 1.432 points. Cold starts
are a major limitation: elastic-net RMSE is 0.904 versus 0.849 for an apparatus
mean. Only three test competitions are available, and Worlds accounts for 66.3%
of the primary test routines. The report discusses these boundaries explicitly.

## Reproduce everything

The raw data are included, so no network is needed after dependencies are installed.
The statistical analysis ran under Python 3.14.7. The installed numerical versions
are recorded in `artifacts/environment.json`; dependency versions are pinned.

From this directory, in a fresh environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python analysis/run_all.py
```

In the existing shared workspace environment:

```bash
../.venv/bin/python analysis/run_all.py
```

All paths are resolved relative to the script location, so scripts also work from
another working directory. Analysis typically takes around 90 seconds on this
machine; other systems vary. Seeds are fixed at 4241. Floating-point and graphics
metadata differences across platforms may prevent byte-identical artifacts;
substantive numerical results should agree. Saved joblib models should be loaded
with the recorded scikit-learn version and only from this trusted local project.

The hidden `.deps` folder is a local tool installation used in this session; it is
excluded from the portable bundle and is not needed after installing requirements.
No external service, credentials, or absolute user path is required by the analysis.

To compile an edited report without regenerating its prose:

```bash
.venv/bin/python analysis/build_report.py
```

To regenerate report prose and tables from numerical outputs, add `--refresh`.
Edit `presentation/slides_source.json` and run `analysis/build_presentation.py` to
rebuild the slides and script; `--refresh` restores the visual-design defaults.
Edit `analysis/build_presentation.py` to change layout or figure construction.
`layout_source.json` is a generated snapshot of the shared PDF/PowerPoint layout,
not the canonical layout editor. The previous text-based deck is archived for comparison.
Direct PowerPoint edits are retained in the PPTX until that file is rebuilt.

If the source CSV is missing, `analysis/fetch_data.py` downloads only the pinned
source and verifies the recorded SHA-256 checksum. This optional step requires
internet access. No explicit dataset license was found in the repository tree;
attribution and the source documentation are preserved.

## Numerical table catalog

- `cohort_summary.csv`, `apparatus_data_summary.csv`, `event_registry.csv`,
  `date_corrections.csv`: data accounting and dates.
- `cv_design.csv`, `cv_all_candidates.csv`, `cv_selected_models.csv`: all time folds,
  candidate hyperparameters, and validation-based selections.
- `test_model_comparison.csv`, `paired_model_differences.csv`: final errors,
  athlete-cluster intervals, and paired comparisons.
- `subgroup_performance.csv`: apparatus, competition, and prior-history strata.
- `feature_ablations.csv`: separately tuned feature sets on the same test cohort.
- `elastic_net_coefficients.csv`, `grouped_permutation_importance.csv`: descriptive
  interpretation and grouped within-apparatus perturbations.
- `sensitivity_analyses.csv`: fixed-origin histories, repeated-history restriction,
  alternative weights, and omission of each test event.
- `cold_start_performance.csv`: no-history test routines.
- `validation_test_shift.csv`: fold-level outcome distributions and errors, including
  the less frequent low-score tail in the final test.
- `prediction_interval_evaluation.csv`, `interval_baseline_comparison.csv`:
  coverage, width, interval score, and an unconditional training-quantile baseline.

`artifacts/test_predictions.csv` links every primary test prediction to its target
and historical feature values. Cold-start predictions, quantile intervals,
selected validation predictions, fitted model files, and frozen choices are also
saved. `data/processed/excluded_records.csv` explains every removed women's record.

## Scope, provenance, and unresolved items

The project retains the original question. Mixed effects, a men's extension, and
new algorithms are not necessary for its approved scope. The PDF proposal has
links but no textual instructor annotations. The screenshot records Genevera
Allen approving the clarified methods and offering help on interpretation and
predictive intervals; those topics are addressed.

The report credits Nathaniel Maretzki with project conception and direction, the
initial modeling plan, and substantial independent data wrangling, preliminary
reporting, and model testing/fitting, including work completed outside this folder
as described by the author. It also records that the author drafted initial code
and prepared a working report draft from preliminary sections, writeups, and notes
before AI expanded the text and helped produce the final reproducible pipeline. The user's later request narrows the
presentation deliverable to slides and a per-slide script; recording is outside
this package. Historical proposal submission cannot be verified locally, and the
original proposal is two pages although the original instructions requested one.
No claim is made about prior submissions or an instructor grade.
