# Final statistical and rubric review

Reviewed December 21, 2026, against the supplied STAT GU 4241 requirements.
This is a critical self-review, not an instructor grade or independent peer review.

## Technical approach (35%)

The analysis addresses the original future-execution question. Dates are parsed
explicitly, the known Varna month error is sourced and corrected, vaults are made
comparable, and repeated score records are removed without collapsing legitimate
rounds. All ten conflicting rows and five inconsistent rows are quarantined rather
than silently repaired. Exact records and reasons are retained.

The forecasting information set is stricter than simple rowwise shifting:
competitions must have ended before the target starts, and every target round uses
that same pre-event information set. Chronological folds, fitted preprocessing,
fixed model weights, and a later final test protect against common leakage errors.
Independent raw-record reconstruction and saved-model prediction checks validate
the execution. Evaluation uses identical rows for competing models and ablations.

The chosen model is elastic net because of validation RMSE, although random forest
has the lower full-feature test RMSE. Both facts are reported. The RF–elastic-net
paired interval includes zero. Pooling is a strong comparator; the final report
emphasizes that much of the benefit is stabilization rather than nonlinear model
complexity. Ablations are explanatory, not a new round of test-set model selection.

Repeated athletes are resampled as complete clusters. The report explicitly limits
bootstrap interpretations to these fitted models and test events. It does not
pretend that 1,094 routines represent 1,094 independent competitions. Test-event
omission and equal-event weighting supplement, rather than repair, the small-event
limitation. Coverage is empirical; quantile intervals have no future-event guarantee.

Lower test error than validation error was also investigated. Scores below six
occur in 10.3% of validation fold 2 but 4.3% of the test. The report explains this
case-mix difference alongside differing training sizes; it does not promise the
same error on all later meets. Exact fold summaries are archived.

Remaining limitations are real design boundaries: only three test competitions,
selected competition participation and qualification, incomplete career coverage,
country/name identity fragmentation, and unobserved current routine content. The
cold-start model performs poorly, so its extrapolation is disclosed and the
population fallback is recommended. No causal interpretation, fall detection, or
judging-validity claim is made.

## Report communication (20%)

The report includes abstract, related work and contributions, data, mathematical
methods, experimental design, results, diagnostics, discussion, limitations,
acknowledgments, precise AI disclosure, and references. The entire report,
including references, is ten pages. Every included table and figure is referenced
in surrounding prose. Results are linked to saved numeric tables and predictions.
Rendered pages are reviewed for clipping, readability, and missing glyphs.

Review improvements include expanding the closest related forecasting precedents,
clarifying conditional score forecasting versus participation prediction, defining
routine versus event weighting in history features, distinguishing mean from median
prediction, and explaining why a lower test score does not change the selected model.

## Presentation communication (20%)

Eight slides cover motivation, provenance, leakage control, methods/results,
apparatus and history, uncertainty, practical implications, and sources/AI use.
Editable PowerPoint includes the per-slide script in speaker notes; a separate
Markdown script includes suggested five-minute timing plus supporting details. The
redesigned deck replaces bullets with an actual historical forecast, data-audit
pipeline, expanding validation timeline, all-seven-method comparison, aligned
ablation/apparatus plots, and held-out predictive ranges with cold-start evidence.
The result figure uses points and uncertainty bars, so its truncated numerical axis
does not exaggerate bar lengths. See presentation_redesign_review.md for the full
redesign audit and per-slide evidence.

The user explicitly requested slides and scripts only. No audio or video is
included, and oral performance is not assessed. A recording, if needed for the
course, is outside this requested deliverable.

## Novelty (10%)

The literature review acknowledges that prior UCSAS work already used mixed
effects and time-series forecasting. The contribution is a combined audited,
event-separated execution-score analysis with direct baseline comparisons,
history ablations, and cold-start limitations. No claim to a new algorithm or
comprehensive literature priority is made.

## Significance and impact (15%)

The author's supplied gymnastics motivation is preserved. The findings provide
concrete information about forecastability and the limited incremental benefit
of model complexity. Wide intervals, subgroup bias, and cold-start failure qualify
practical use. Forecasts are not proposed as stand-alone selection decisions.

## Administrative and scope review

The report credits the author's project conception/direction and independent data
wrangling, preliminary reporting, and initial model testing/fitting, including the
substantial work outside this folder described by the author. It distinguishes
that work from AI assistance with the reproducible final analysis and report. The
author's clarified sequence is recorded: independently drafted initial code and a
working report draft of preliminary sections/writeups/notes preceded AI expansion
and additional drafting. This documents the reported process without claiming that
a complete first manuscript was independently written or certifying the
instructor's interpretation of the original first-draft rule. The original proposal and screenshot are
preserved. No textual instructor annotations exist in the supplied proposal PDF;
only its hyperlinks are present. The original two-page proposal differs from the
one-page historical instruction, and submission history is unverified. No
backdated claim, fabricated student work history, or external submission is made.

## Verification evidence

See `verification_results.json` for the final checks and `report_layout_audit.json`
for the rendered PDF. The final checks cover data checksum, identity keys, score
bounds, temporal separation, independent history reconstruction, selected model,
saved predictions and reported metrics, interval coverage, page count and text
bounds, figure exports, presentation slides, speaker notes, and per-slide scripts.
No known computational or mathematical error remains after these checks. The
limitations above remain part of the findings, not defects that can be corrected
without additional data.
