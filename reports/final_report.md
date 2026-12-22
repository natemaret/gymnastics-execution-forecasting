# Forecasting Execution Scores in Elite Women's Artistic Gymnastics

**Nathaniel Maretzki**  •  STAT GU 4241 · Statistical Machine Learning  •  December 21, 2026

## Abstract

This study forecasts women's execution scores from earlier competitions on the same apparatus using the UCSAS 2022–2023 archive. After cleaning, 8,392 routines remain. Three expanding chronological validation folds select model settings, and 1,094 later routines from 215 athletes in three competitions provide the primary test set. The validation-selected elastic net achieves test RMSE 0.558 and MAE 0.403 execution-score points, compared with 0.618 and 0.430 for the athlete's historical apparatus mean. The paired athlete-cluster 95% bootstrap interval for the RMSE difference is [-0.093, -0.031]. Simple pooling is competitive, and recent-history features add little to long-run summaries. Errors are largest on beam and bars. Competition records therefore support useful forecasts, although wide predictive intervals, poor no-history performance, and the small number of test competitions limit their practical reach.

## 1. Introduction

As a former Level 10 gymnast, I was interested in how much an athlete's usual execution carries over to the next competition. A difficult routine may still lose points for form, control, or landings, making execution a useful forecasting target in its own right. I use published competition records to examine how well a gymnast's previous performances on an apparatus predict the next recorded execution score.

### Related work

Mack et al. (2019) modeled judging scores from movement kinematics, including recurrent neural networks. Hu et al. (2026) used video-derived biomechanical features and support vector regression for men's floor elements. Both approaches use information about the performance being scored. Historical forecasting instead relies on what was known before that performance. Related UCSAS projects already address this problem: Nagib, Benson, and Chu (2024) fitted apparatus-specific mixed-effects models and simulated Olympic teams under different medal priorities, while Ravichandran and Thomas (2024) developed time-series forecasts and prediction intervals for selected Olympic contenders. Here I examine individual future execution scores across the broader women's archive, with particular attention to event timing, sparse histories, and the value of recent versus long-run performance.

### Research questions and contributions

I test the hypothesis that an athlete's earlier apparatus scores improve forecasts beyond an apparatus average. Further comparisons examine whether recent performances add information to long-run summaries, whether nonlinear models improve regularized regression, and how error varies with apparatus and recorded experience. The study extends existing gymnastics forecasting work through an audited, competition-separated evaluation that combines baseline comparisons, history-feature ablations, and explicit assessment of athletes without recorded apparatus history.

<!-- pagebreak -->

## 2. Data and data quality

The UCSAS repository contains athlete names, country, competition date ranges, event and round, apparatus, rank, difficulty, execution, penalty, and total score (UCSAS, 2024). The 2022–2023 file has 24,434 rows across women and men. I restrict the analysis to women's events; after cleaning, the archive contains 872 normalized athlete identifiers from 94 countries and 38 competitions. Table 1 accounts for the retained routines. The original CSV, repository version, and SHA-256 checksum are saved with the project.

| Audit step | Rows remaining |
| --- | --- |
| Women in original file | 9,302 |
| Exclude second vaults (760) | 8,542 |
| Remove duplicate performances (135) | 8,407 |
| Quarantine conflicting keys (10) | 8,397 |
| Quarantine inconsistent score arithmetic (5) | 8,392 |

*Table 1. Sequential cleaning of women's records. Exact exclusions, original row identifiers, and reasons are saved in data/processed/excluded_records.csv.*

Rows coded VT or VT1 are retained as first vaults; VT2 rows are excluded. Each vault target is therefore an individual performance. Some routines appear twice with identical scores but different ranks, so deduplication ignores rank while preserving distinct rounds. Five athlete–event–round–apparatus keys contain conflicting records; all ten rows are set aside. A further five rows fail the check D + E − penalty = total within 0.011 points. Missing penalty is treated as zero for this check only. Target scores are never imputed.

Athlete identifiers combine normalized first and last names with country. Normalization removes differences in accents, case, and punctuation; names are otherwise matched exactly. Remaining spelling differences or country changes may split an athlete's history. Figure 1A shows the different score distributions across apparatuses, which motivates including apparatus in the prediction models.

![Figure 1. Cleaned execution-score distributions (A; box plots omit individual outliers) and eligible routines by competition start (B). The September 2023 cutoff separates model development from final evaluation. BB: beam; FX: floor; UB: bars; VT: first vault.](../figures/01_data_and_design.png)

<!-- pagebreak -->

## 3. Forecast target and historical features

The target y(i,a,c,r) is athlete i's execution score on apparatus a in round r of competition c. Each forecast is made before the competition begins and concerns a routine that is subsequently observed. Participation, qualification, injury withdrawal, and routine counts are outside this forecasting task. Future round and current routine difficulty are excluded from the predictors.

Let s(c) and e(c) be a competition's recorded start and end dates. The available history for a target routine is

**H(i,a,c) = {prior routines of athlete i on apparatus a from event c′: e(c′) < s(c)}.**

Every source competition must have ended before the target starts. This excludes overlapping meets and all rounds of the target meet. Exact routine timestamps are unavailable, so each round uses the same pre-event information cutoff. Histories update after a meet has ended; Figure 1B shows the resulting event order.

| Feature group | Predictors and definitions |
| --- | --- |
| Apparatus | Four indicators: BB, FX, UB, VT |
| Recent history | Last-event mean E; mean E over last 3 events; last-event mean D; days since last event |
| Long-run history | Prior-routine mean E and SD(E); prior-routine mean D; numbers of prior routines and events |

*Table 2. Full predictor set: nine numerical history features and four apparatus indicators. E and D are execution and difficulty points. Experience refers only to appearances recorded in this dataset.*

The historical-mean baseline averages prior routines, giving more weight to meets with more recorded rounds. Recent features first average routines within each event, then use the last event or the last three event means. This construction accommodates the unknown within-meet order. SD(E) is the sample standard deviation and is missing when only one prior routine exists. Missing numerical predictors are filled with training medians and scaled using training means and standard deviations, with preprocessing refitted inside each validation fold.

The source dates the 2022 Varna event March 26–29; FIG lists May 26–29 (FIG, 2022). I correct this month before constructing histories. The U.S. championships use their full official windows, August 18–21, 2022 and August 24–27, 2023 (USA Gymnastics, 2022, 2023), to avoid assigning every routine to the first day. The corrections and source links are recorded in tables/date_corrections.csv.

The primary cohort requires at least one earlier routine on the same apparatus. First observed performances are excluded from model training and assessed separately as cold starts. The fitted design consists of apparatus indicators and the historical features in Table 2. Current execution, total score, rank, penalty, difficulty, round, athlete identity, country, competition, and location are excluded. Difficulty enters through earlier routines only.

<!-- pagebreak -->

## 4. Models and experimental design

I select hyperparameters with three expanding chronological folds (Table 3). Training contains only competitions that ended before the next validation window. Within each window, histories update between completed meets while fitted parameters remain fixed. Pooled validation RMSE across all 2,054 validation routines determines the selection. This weights each routine equally and preserves the forecast order, unlike random cross-validation.

| Fold | Training through | Validation period | Train / validation n |
| --- | --- | --- | --- |
| 1 | 2022 | February–March 2023 | 1,574 / 562 |
| 2 | March 2023 | April–May 2023 | 2,136 / 699 |
| 3 | May 2023 | June–August 2023 | 2,835 / 793 |

*Table 3. Event-separated forward validation. Exact dates, event counts, and sample sizes are saved in tables/cv_design.csv. No September–October targets enter tuning.*

The four baselines are the training apparatus mean, the athlete's historical apparatus mean, the last-event mean, and a pooled historical mean. Pooling smooths the athlete's average toward the training apparatus average using (n × historical mean + k × training apparatus mean) / (n + k), where n is the number of prior routines. The validation grid k ∈ {1, 3, 5, 10, 20} selects k = 3. This rule provides a simple shrinkage comparator without fitting a mixed-effects model.

Elastic net combines squared-error loss with L1 and L2 penalties (Zou and Hastie, 2005). For the predictor vector z, which contains standardized numerical features and binary apparatus indicators, the objective is

**(1 / 2N) Σ(y − β₀ − zᵀβ)² + λ[ρ ||β||₁ + (1 − ρ)||β||₂² / 2].**

The grid uses λ ∈ {0.001, 0.01, 0.1} and ρ ∈ {0.1, 0.5, 0.9}; validation selects λ = 0.01 and ρ = 0.9. Apparatus indicators are penalized alongside the numerical features. Random forests average 250 trees (Breiman, 2001), with depth {4, unlimited}, minimum leaf size {5, 20}, and feature fraction {0.7, 1.0}. The selected forest has depth 4, leaf size 20, and all features. Squared-loss gradient boosting (Friedman, 2001) varies tree count {100, 250}, learning rate {0.03, 0.08}, and depth {1, 2}, with minimum leaf size 15. Validation selects 100 depth-one trees and learning rate 0.08. Boosting is implemented with standard regression trees.

Each selected full-feature model is refitted on 3,628 eligible routines from 366 athletes in 32 competitions ending before September 1, 2023. The primary test comprises 1,094 routines from 215 athletes in three later competitions. Fitted parameters remain fixed during testing; results from a completed test meet can enter the history for a later meet. A second evaluation freezes all histories at the September cutoff. I leave the optional men's and mixed-effects extensions out of scope to focus on these comparisons. Historical summaries and pooling account for earlier athlete performance, while the uncertainty calculation resamples repeated observations together.

<!-- pagebreak -->

## 5. Out-of-sample results

Table 4 and Figure 2 compare the four baselines and three learned models on the same test routines. The learned models use the full predictor set. RMSE is the primary criterion and gives greater weight to large misses; MAE is the average absolute miss. Both are in execution-score points. Model selection is fixed before calculating these test metrics, and all candidate grids and predictions are saved.

| Model | CV RMSE | Test MAE | Test RMSE | RMSE 95% interval |
| --- | --- | --- | --- | --- |
| Apparatus mean | 0.749 | 0.511 | 0.671 | [0.628, 0.714] |
| Historical mean | 0.759 | 0.430 | 0.618 | [0.574, 0.664] |
| Last event | 0.840 | 0.485 | 0.706 | [0.654, 0.764] |
| Pooled history | 0.675 | 0.416 | 0.572 | [0.535, 0.608] |
| Elastic net | 0.674 | 0.403 | 0.558 | [0.520, 0.597] |
| Random forest | 0.682 | 0.401 | 0.552 | [0.516, 0.590] |
| Gradient boosting | 0.684 | 0.406 | 0.561 | [0.523, 0.599] |

*Table 4. Full-feature comparison. CV scores are used for selection and are optimistic estimates for selected candidates; the later test is the final evaluation. Bootstrap intervals condition on these fitted models and competitions.*

Elastic net improves historical-mean RMSE by 9.7%, or 0.060 points. The paired difference is -0.060, with a 95% interval of [-0.093, -0.031]. Pooling obtains much of this improvement on its own: elastic net gains a further 0.014 points over pooled history, with paired interval [-0.024, -0.002]. For these data, stabilizing the historical average accounts for a substantial share of the gain.

Random forest has the lowest test RMSE among the full-feature models, 0.552, a difference of 0.006 from elastic net. Elastic net remains the primary model because it had the lowest validation RMSE. The last-event baseline performs poorly compared with the historical average, suggesting that a single recent meet is a noisy guide to the next performance.

![Figure 2. Test MAE and RMSE with 2,000 athlete-cluster percentile bootstrap intervals. Complete athlete clusters, including all their routines and apparatuses, are resampled; comparisons use paired samples. Intervals describe athlete variation conditional on the three test events, not uncertainty over future judging panels or training samples.](../figures/02_model_comparison.png)

<!-- pagebreak -->

## 6. Apparatus and recorded history

The errors differ more across apparatuses than across model classes. Beam and bars have the largest elastic-net RMSEs, followed by floor and first vault (Table 5; Figure 3A). On vault, the historical mean already matches elastic net to within one thousandth of a point. The improvements on beam and bars are larger.

| Apparatus | Test n | History RMSE | Elastic-net RMSE | Elastic-net MAE |
| --- | --- | --- | --- | --- |
| BB | 282 | 0.784 | 0.671 | 0.538 |
| FX | 273 | 0.500 | 0.467 | 0.344 |
| UB | 282 | 0.718 | 0.660 | 0.473 |
| VT | 257 | 0.350 | 0.350 | 0.239 |

*Table 5. Apparatus-specific test errors, in execution-score points. Different athlete and event compositions make these descriptive comparisons, rather than controlled tests of an apparatus effect.*

![Figure 3. Historical mean and validation-selected elastic net by apparatus (A) and number of earlier recorded competitions on the target apparatus (B). Prior-event bins contain 347, 438, 245, and 64 routines. Athletes may appear in more than one bin. Curves are descriptive; event mix and athlete selection vary across groups.](../figures/03_apparatus_and_history.png)

Error does not decline steadily with recorded history (Figure 3B). Elastic-net RMSE for one, two–three, four–six, and seven-plus prior events is 0.573, 0.533, 0.609, 0.420. In particular, the four–six group is harder to forecast than the two–three group. Each stratum contains a different mix of athletes and competitions, so this curve cannot isolate the benefit of adding records to the same athlete's history. Recorded appearances also omit experience outside the archive.

The largest benefit over the raw history mean occurs with only one earlier event: elastic-net RMSE is 0.573 against 0.726. Among routines with at least two prior events, the corresponding values are 0.551 and 0.561. The apparent gain therefore depends on which histories are represented in the evaluation. History availability remains relevant to interpreting the model, even though the explicit history-count coefficients are shrunk to zero.

A first vault is a brief performance; floor, bars, and beam require execution quality to hold across a longer sequence. Training may make an individual skill reliable while balance checks, release timing, or fatigue still affect the complete routine. These are possible explanations for the pattern, but the archive contains no training exposure or individual-error labels to test them. Vault's smaller absolute error should also be read against its tighter score distribution. Bars and beam have very similar RMSEs.

<!-- pagebreak -->

## 7. What information helps?

For the ablations, I retune and refit each feature set using the same chronological folds, then evaluate it on the primary test cohort. Every model includes apparatus. The recent and long-run blocks are defined in Table 2; they overlap in information because recent routines also contribute to the historical average.

| Feature set | Elastic net | Random forest | Boosting |
| --- | --- | --- | --- |
| Apparatus only | 0.669 | 0.671 | 0.670 |
| Recent only | 0.563 | 0.563 | 0.562 |
| Long-run only | 0.557 | 0.553 | 0.551 |
| All history | 0.558 | 0.552 | 0.561 |

*Table 6. Ablation test RMSE. The full-feature models define the prespecified primary comparison; ablations are explanatory analyses, not an opportunity to select a new primary model after seeing test scores.*

![Figure 4. Separately tuned feature ablations on the same test routines (A) and full elastic-net numerical coefficients (B). Numerical coefficients are execution-score points per one training standard deviation; imputation occurs before scaling. Correlated features and penalization limit individual coefficient interpretations.](../figures/04_ablation_and_coefficients.png)

Adding athlete history substantially improves on apparatus alone (Table 6; Figure 4A). Long-run-only elastic net reaches RMSE 0.557, almost identical to 0.558 with all features; recent-only RMSE is 0.563. Recent information therefore adds little accuracy to the long-run model on this test. Boosting also performs better with the long-run block alone than with the full feature set. These ablations support a compact history representation for further evaluation.

Historical mean execution has the largest retained numerical coefficient in the full elastic net: 0.288 points per training SD. Historical mean difficulty follows at 0.115, recent-three-event execution at 0.103, and last-event execution at 0.024 (Figure 4B). Variability and both history-count coefficients are zero after regularization. Correlation among these summaries limits the interpretation of any one coefficient. Jointly permuting numerical feature blocks within apparatus increases RMSE by about 0.121 for long-run history and 0.013 for recent history, averaged over 30 shuffles. This perturbation describes the fitted rule's reliance on each block; the retrained ablations assess how well the model can perform with that information removed.

<!-- pagebreak -->

## 8. Diagnostics and robustness

The observed-minus-predicted residuals in Figure 5A have a pronounced negative tail: some low-scoring routines remain far below the forecasts. The archive has no fall indicator, so the underlying mistakes cannot be identified from these residuals. Mean errors also vary by apparatus. Elastic net underpredicts beam by 0.139 points on average and overpredicts bars by 0.121, despite having little overall bias.

![Figure 5. Residuals from elastic net (A) and elastic-net RMSE by test competition (B). Test routines include 725 at Worlds, 114 at the Asian Games, and 255 at the Pan American Games. Worlds supplies 66.3% of the primary test, limiting conclusions based on a routine-weighted aggregate.](../figures/05_residuals_and_competitions.png)

| Sensitivity | History mean | Elastic net | Random forest |
| --- | --- | --- | --- |
| Frozen Sep 1 histories | 0.633 | 0.566 | 0.560 |
| At least 2 earlier events | 0.561 | 0.551 | 0.546 |
| Equal athlete weights | 0.629 | 0.579 | 0.577 |
| Equal event weights | 0.639 | 0.584 | 0.574 |

*Table 7. Test RMSE under alternative history rules, eligibility, and weights. For equal athlete or event weights, squared errors are first averaged within each unit, then averaged across units and square-rooted.*

Freezing histories at September 1 increases elastic-net RMSE from 0.558 to 0.566, while retaining its advantage over the historical mean (Table 7). Omitting each test meet in turn gives elastic-net RMSEs of 0.546–0.603 and historical-mean RMSEs of 0.610–0.653. The comparison is therefore consistent across these omissions. It still rests on only three test meets: athlete-cluster intervals do not capture the effects of a new judging panel, event conditions, or season, and three event clusters are too few for reliable event-level bootstrap inference.

The validation and test sets also differ in their low-score tails. Scores below 6 account for 10.3% of validation fold 2 and 4.3% of the test. The lower test RMSE thus occurs with both more training data and a different mix of outcomes and competitions.

The 280 test routines without earlier apparatus history are substantially harder to predict. Elastic-net RMSE is 0.904, compared with 0.849 for the training apparatus mean. Filling missing histories with medians extrapolates beyond the history-eligible training population. An application would need a separate rule for these cases; the population baseline is the better option in this evaluation.

<!-- pagebreak -->

## 9. Exploratory predictive intervals

Three boosted quantile models estimate the 10th, 50th, and 90th conditional percentiles from the same history features. They minimize quantile loss, ρ(q,u) = u[q − 1(u < 0)] (Koenker and Bassett, 1978). I fix the settings before test evaluation: 150 trees, depth 2, learning rate 0.03, and minimum leaf size 20. This exploratory extension uses no test-guided tuning or calibration.

| Apparatus | n | Coverage | Mean width | Interval score |
| --- | --- | --- | --- | --- |
| Overall | 1094 | 84.2% | 1.432 | 1.923 |
| BB | 282 | 84.4% | 1.923 | 2.322 |
| FX | 273 | 82.4% | 1.258 | 1.729 |
| UB | 282 | 87.6% | 1.680 | 2.274 |
| VT | 257 | 82.1% | 0.804 | 1.306 |

*Table 8. Evaluation of nominal 80% prediction intervals. Width and interval score are in execution-score points; lower interval score is better and penalizes both excessive width and missed outcomes. No quantile crossings occurred.*

![Figure 6. Observed coverage by apparatus relative to the nominal 80% level (A), and intervals for a deterministic rank-spaced subset of 70 routines ordered by predicted median (B). Intervals concern future individual outcomes, rather than uncertainty about a mean or athlete ability.](../figures/06_prediction_intervals.png)

The intervals cover 84.2% of test outcomes at mean width 1.432 (Table 8; Figure 6). Training-only unconditional apparatus quantiles cover 80.3% at width 1.639 and interval score 2.261; the conditional intervals have the better interval score, 1.923. The median forecast has MAE 0.390, consistent with its absolute-error objective, while the primary model was selected for RMSE. Coverage exceeds the nominal level in these test competitions; its behavior in a new season remains untested.

### Limitations

The archive samples selected competitions and gives an incomplete account of each athlete's career. Name variation can fragment histories, and source-level score errors may survive the audit. Participation and progression to later rounds are selective. Repeated rounds within a meet also provide correlated observations, so recorded routine counts overstate the amount of independent information. The two-season window offers limited evidence about new scoring rules or judging conditions, and the no-history results restrict the model's usefulness for newly observed athletes. The evaluation concerns published execution scores; it cannot establish judging accuracy, injury risk, or the causal effect of changing difficulty.

<!-- pagebreak -->

## 10. Discussion and conclusion

Competition history provides useful information about the next execution score. Much of the improvement over an athlete's raw average comes from pooling or regularization, and long-run summaries perform well without a large set of recent-history features. Flexible trees produce only small additional differences among the full-feature forecasts. This makes simple pooled and regularized models useful starting points for this dataset. Apparatus-specific errors, wide individual intervals, and poor cold-start performance place clear limits on their use. Forecasts can inform expectations, but they should not be used alone for athlete selection or treated as measures of intrinsic ability.

The next step is to lock the present procedure and evaluate a later season across more independent meets. More complete histories and routine-level dates would improve the information available at each forecast. A separate cold-start rule should be included in that evaluation. Together, these checks would show how well the present findings carry beyond the competitions used here.

### Acknowledgments and AI-use statement

I conceived the project and formulated its research question, drawing on my experience as a former Level 10 gymnast. I selected the dataset, developed the initial modeling plan, independently drafted the initial analysis code, and completed most of the data wrangling, preliminary reporting, and initial model testing and fitting. Before using AI to develop the report further, I had prepared a working draft consisting of preliminary report sections, analytical writeups, and analysis notes. I directed the project's scope and methodological priorities. Genevera Allen's feedback helped confirm the scope, and I thank the UCSAS organizers and original results providers for making the competition archive available. This is an individual project.

I used OpenAI Codex as a writing and computational tool to build on this independent work. For the report, AI expanded the working draft, filled gaps in explanations, helped organize and revise the writing, and drafted additional text. AI also assisted with generating and revising code for the final reproducible pipeline, debugging, additional model runs and verification checks, figure and table preparation, and source checking. The reported numerical results are linked to executed analysis and saved computational outputs.

## References

Breiman, L. (2001). Random forests. *Machine Learning, 45*, 5–32. https://doi.org/10.1023/A:1010933404324

FIG. (2022). *World Challenge Cup: Varna, May 26–29, 2022*. Official event directives. https://www.gymnastics.sport/asset.php?id=fidb_12199

Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *Annals of Statistics, 29*(5), 1189–1232. https://doi.org/10.1214/aos/1013203451

Hu, W., Liang, B., Zhang, H., Wu, M., Zhang, Q., and Kortas, J. (2026). Markerless gymnastics score prediction using biomechanical feature-group attention SVR. *Applied Sciences, 16*(17), 8523. https://doi.org/10.3390/app16178523

Koenker, R., and Bassett, G., Jr. (1978). Regression quantiles. *Econometrica, 46*(1), 33–50. https://doi.org/10.2307/1913643

Mack, M., Bryan, M., Heyer, G., and Heinen, T. (2019). Modeling judges' scores in artistic gymnastics. *Open Sports Sciences Journal, 12*, 1–9. https://doi.org/10.2174/1875399X01912010001

Nagib, M., Benson, C., and Chu, J. (2024). Road to gymnastics gold: Constructing the winning USA teams for the 2024 Olympics. *UCSAS 2024 conference abstract*. https://statds.org/events/ucsas2024/sessions.html

Ravichandran, K., and Thomas, A. (2024). Finding the optimal artistic gymnastics teams for the Paris 2024 Olympics using regression trees, time-series, and simulation. *UCSAS 2024 conference abstract*. https://statds.org/events/ucsas2024/sessions.html

UCSAS. (2024). *USOPC Data Challenge: dataset and conference abstracts*. Dataset: https://github.com/ucsas/gym2024data ; related team-selection and forecasting projects: https://statds.org/events/ucsas2024/sessions.html

USA Gymnastics. (2022, 2023). *U.S. championship event dates*. https://usagym.org/events/2022-oofos-u-s-gymnastics-championships/ ; https://usagym.org/all-time-greats-set-for-2023-xfinity-u-s-gymnastics-championships/

Zou, H., and Hastie, T. (2005). Regularization and variable selection via the elastic net. *Journal of the Royal Statistical Society: Series B, 67*(2), 301–320. https://doi.org/10.1111/j.1467-9868.2005.00503.x
