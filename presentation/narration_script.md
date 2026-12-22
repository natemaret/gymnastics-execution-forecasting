# Presentation script by slide

Author: Nathaniel Maretzki. Suggested spoken duration: five minutes.

The main script is the timed talk; methodological details are supporting notes for questions. Timings are a rehearsal guide.

## Slide 1: Can past routines predict future execution scores? (00:00–00:30)

### Spoken script

I ask whether a gymnast's next execution score can be forecast from earlier competition results alone. Execution reflects how well a routine is performed, separately from its difficulty. My motivation comes from my experience as a Level Ten gymnast. This opening uses an actual held-out beam routine: earlier meet averages are observed, while the next meet receives a predictive range. The illustration introduces the task; the conclusions come from the full test set.

### Methodological detail

The opening uses row 11757, a beam qualification routine at the Asian Games beginning September 24, 2023. Selection depends on recorded history and model forecasts, not the target outcome or forecast error. The plot displays the last four prior event means and the saved 10th, 50th, and 90th quantile-boosting forecasts. This is an illustrative conditional forecast, not an estimate of sample-wide predictive accuracy. Participation and qualification are not predicted; the target is the score of a routine that is observed.

## Slide 2: An audited archive yields 8,392 routines (00:30–01:06)

### Spoken script

The UCSAS archive starts with nine thousand three hundred two women's records. Auditing removes seven hundred sixty second vaults, one hundred thirty-five duplicate performances, and fifteen conflicting or arithmetically inconsistent records. The result is eight thousand three hundred ninety-two routines, eight hundred seventy-two athlete identifiers, thirty-eight competitions, and four apparatuses. The chart shows the actual apparatus counts. I also correct Varna twenty twenty-two from March to May using the FIG schedule, because an incorrect date can put future scores into the past.

### Methodological detail

The source CSV contains 24,434 routines across women and men; 9,302 is the women's subset, not the entire source archive. VT and VT1 identify the first vault; VT2 is excluded. Deduplication ignores rank but preserves rounds. Conflicting natural keys contribute ten exclusions, and score arithmetic contributes five. Identity normalization removes accents, punctuation, and case differences but does not use fuzzy matching. Missing or unrecorded history remains a limitation.

## Slide 3: Only completed meets can inform a forecast (01:06–01:51)

### Spoken script

Three expanding chronological folds separate training from validation. The first validates early twenty twenty-three, the second April and May, and the third June through August. Hyperparameters minimize pooled validation root mean squared error. Imputation and scaling are fitted only within each training fold. Final fitting uses three thousand six hundred twenty-eight eligible routines; three later competitions provide one thousand ninety-four test routines. The bottom diagram shows the essential rule: an earlier meet must end before the target meet starts. Same-meet rounds are unavailable. Model weights stay fixed during testing, although histories can update after a completed test meet.

### Methodological detail

Training is purged using event end dates. The validation windows are January–March, April–May, and June–August 2023. Their actual first routine dates differ from calendar-window starts. The September 1 boundary freezes fitted parameters, not all future history updates. Each target has its own information cutoff at its event start. Current execution, total, difficulty, rank, penalty, round, competition identity, country, and athlete identity are excluded as fitted predictors. Only historical difficulty is allowed. The primary cohort requires prior apparatus history; this differs from the complete 8,392-routine archive.

## Slide 4: History helps; model complexity adds less (01:51–02:39)

### Spoken script

The dot plot compares all seven methods on identical test routines. Lower error is better. Elastic net is highlighted because it was selected by chronological validation, before test scores were examined. Its test root mean squared error is zero point five five eight, compared with zero point six one eight for the athlete's historical apparatus mean: a nine point seven percent reduction. Pooled history is competitive. Random forest has slightly lower realized test error, but its paired difference from elastic net includes zero. The plotted intervals resample complete athlete clusters and condition on these three test competitions.

### Methodological detail

The seven methods are apparatus mean, athlete historical mean, last-event mean, tuned pooled history, elastic net, random forest, and gradient boosting. Elastic-net alpha=0.01 and l1_ratio=0.9 were selected on validation. RF uses 250 depth-4 trees, leaf size 20, and all features. Boosting uses 100 depth-1 trees, learning rate 0.08, and leaf size 15. Pooled history uses k=3. The paired elastic-net minus historical-mean RMSE difference is -0.060 points, with conditional 95% athlete-cluster interval [-0.093,-0.031]. RF minus elastic net has interval [-0.016,0.003]. Marginal intervals on the plot are not a substitute for those paired comparisons.

## Slide 5: Long-run history carries most of the signal (02:39–03:22)

### Spoken script

The left panel compares separately tuned elastic-net feature sets on the same test routines. Long-run history alone reaches zero point five five seven root mean squared error, essentially the all-history model's zero point five five eight. Recent history alone reaches zero point five six three. Their visual closeness is intentional: the common scale avoids exaggerating tiny differences. The right panel uses the same error scale and shows larger descriptive differences by apparatus, with beam and bars harder to predict than first vault. These comparisons do not identify causal apparatus effects.

### Methodological detail

Apparatus indicators are included in every ablation. Recent history comprises last-event E, last-three-event E, last-event D, and time since the previous event. Long-run history comprises prior mean/SD execution, mean difficulty, and prior routine/event counts. Feature groups share information because recent routines contribute to the long-run average. Each feature set has fresh forward-validation tuning. Ablations explain the existing models and do not change the prespecified primary model after test inspection. Apparatus differences also reflect athlete and event composition.

## Slide 6: Individual routines remain hard to pin down (03:22–04:05)

### Spoken script

These four ranges use actual saved held-out predictions, one illustrative routine per apparatus, chosen by forecast values rather than outcomes. A nominal eighty percent predictive interval describes a range for an individual future execution score. Across the full test, mean width is one point four three points and empirical coverage is eighty-four point two percent. The four examples do not estimate that coverage. Without recorded history, elastic-net root mean squared error rises to zero point nine zero four, worse than the population apparatus baseline. Only three test competitions are available, with Worlds contributing about two thirds of routines.

### Methodological detail

Prediction ranges are the 10th and 90th quantile-boosting forecasts; the central mark is its predicted median, not the elastic-net conditional mean. Quantile models use 150 trees, depth 2, learning rate 0.03, and leaf size 20, fixed without test-guided calibration. Their overall mean width is 1.43155 and coverage 0.841865. The four plotted row IDs are recorded in figures/heldout_interval_examples.csv. A bars observation lies beyond its displayed upper endpoint; it was not selected because it missed. Cold-start results use 280 no-history routines, distinct from the 1,094 primary test routines. Coverage is empirical, not a guarantee under new competitions or seasons.

## Slide 7: Useful signal comes with substantial uncertainty (04:05–04:35)

### Spoken script

Three findings carry forward. Athlete history contains predictive information. Regularization and simple pooling provide competitive forecasts, with only modest differences among model classes here. Individual outcomes remain uncertain, especially when earlier scores are unavailable. These are associations with published scores, not causal effects or a measure of judging correctness. The next step is to lock this forecasting procedure and test it on an independent future season with more meets and a dedicated cold-start rule.

### Methodological detail

The nine point seven percent figure compares full-feature elastic net with the raw athlete historical mean, not every possible baseline. Pooled history is within 0.014 RMSE points of elastic net. The 1.43-point width is the average 80% prediction-interval width across all primary test routines. Event-level uncertainty is not captured by the athlete bootstrap; the final test contains only three meets and Worlds contributes 725 of 1,094 routines. Independent-season evaluation should preserve the information rules and avoid changing the procedure based on future outcomes.

## Slide 8: References and contributions (04:35–05:00)

### Spoken script

I developed the research question from my gymnastics background, selected the dataset, outlined the modeling comparisons, and directed the project. OpenAI Codex supported implementation, debugging, model execution, source checking, visualization, and drafting and revision of the report and presentation. These references place the work alongside existing biomechanics, forecasting, and statistical methods. Full citations, source code, predictions, and checks accompany the report.

### Methodological detail

The complete report credits the author's project conception, proposed modeling plan, dataset choice, and overall direction, and accurately identifies AI assistance. Prior UCSAS mixed-effects and time-series projects establish that gymnastics forecasting itself is not new. The contribution is the combined event-separated evaluation, data audit, feature ablations, and cold-start assessment. Complete references, including DOI links and event-date sources, appear in the final report.
