# Project plan and decisions fixed before model evaluation

Date: December 21, 2026. Scope: supplied proposal, final-project instructions PDF,
and approval screenshot in `final_proj`. Original files are preserved.

## Research question
Can earlier competition results predict a woman's future execution score on the
same apparatus? Which history summaries help, and how does predictability vary
by apparatus and amount of recorded history?

Hypotheses: history improves on apparatus means; recent scores may supplement
long-run averages; nonlinear models may improve on elastic net; apparatus and
history availability may change forecast errors. These are predictive questions,
not causal effects or an objective measure of judging accuracy.

## Design
- Public UCSAS 2022–2023 data, pinned repository version; women's events only.
- Predict individual routine E-score, retaining VT or VT1 and excluding VT2.
- Normalize names conservatively and retain country in the identity key.
- Deduplicate identical performance records ignoring rank; quarantine conflicting
  records or invalid score arithmetic rather than inventing corrected scores.
- Correct Varna 2022 from March to May using the FIG event schedule. Use broad
  competition windows for U.S. championships, with sourced corrections recorded.
- Every history feature uses events whose end precedes the target event start.
  No same-event results, current difficulty, current total, rank, penalty, round,
  country, athlete identity, or competition identity enter the fitted predictors.
- Primary cohort: at least one prior recorded performance on the apparatus;
  cold-start predictions reported separately with fitted training imputation.
- Features: apparatus, historical execution mean/variability, last event mean,
  last-three-event mean, historical difficulty, prior routines/events, time gap.
- Baselines: fitted apparatus average, historical apparatus-specific athlete
  mean, last event mean, and tuned partial pooling of historical means.
- Models: elastic net, random forest, squared-loss gradient boosting. Standard
  gradient boosting implements the approved boosting comparison without requiring
  XGBoost. Mixed effects and men's analysis were optional and are out of scope;
  athlete clustering and partial pooling address repeated records at course level.
- Three expanding time folds: train 2022 / validate Jan–Mar 2023; train through
  Mar / validate Apr–May; train through May / validate Jun–Aug. Purge overlapping
  events using event end dates. Primary tuning metric is pooled routine RMSE;
  MAE is secondary. All preprocessing refitted inside each fold.
- Final fit before September 2023; test September–October. Model weights fixed;
  histories may update after a completed test event (rolling deployment).
- Sensitivities: histories frozen at September 1; at least two prior events;
  athlete-weighted and competition-weighted error; leave-one-test-event-out;
  cold-start cohort; same-test-row feature ablations with separately tuned models.
- Athlete-cluster bootstrap for conditional test uncertainty; event dependence
  assessed descriptively because only three late competitions are available.
- Exploratory 80% prediction intervals from quantile boosting (fixed modest
  structure selected without test labels), with coverage, width, and interval score.
  No exchangeability or formal future-competition coverage guarantee is claimed.

## Deliverables
Executed portable Python analysis; raw-data provenance and audit; saved predictions,
CV grids, model objects, figures in vector PDF and 300 dpi PNG, numerical tables;
report source and <=10-page PDF; five-minute slide presentation and timed narration;
README, dependencies, compliance checklist, final review, and verification output.

## Supplied feedback and stipulations
The proposal PDF has hyperlink annotations only: no textual instructor annotations.
The screenshot records Genevera Allen approving the clarified modeling scope and
offering pointers on intervals, interpretation, and quantile regression. These are
addressed through model comparisons, coefficients/ablation, and interval evaluation.
The author-contribution statement credits the original research question, proposed
model comparisons, and overall project direction, while acknowledging AI support
for implementation, computational execution, and drafting. Prior proposal
submission and any earlier presentation submission cannot be verified locally.

## Presentation scope update

The user subsequently requested slides and a script for each slide, with no video.
The final deliverables follow that direction: slide PDF/editable source and a timed
script. Generated video/audio were removed and are not part of the project.
