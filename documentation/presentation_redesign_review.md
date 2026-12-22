# Visual presentation redesign review

Eight slides are retained. The existing builder and canonical slide source are
modified; this is an implemented redesign with a regenerated PDF and editable
PowerPoint. The prior text-based deck, source, and script are preserved in
`presentation/archive/pre_visual_redesign/`. No data, model fits, report findings,
or recorded model selections were changed.

## Design and validation

Narrative prose on slides 1–7 decreases from **288 to 99 words: 65.6%**. This
comparison includes titles and prose/captions and excludes chart/data labels,
diagram labels, the repeated footer, and the references/contributions slide.
The measurement is saved with its definition in `presentation/design_audit.json`.
Each substantive slide reserves approximately 65% of its full canvas for its main
visual region; the opening reserves more space for the dominant research question.

The design uses a white background, dark text, consistent teal emphasis, and gold
validation / indigo test indicators. There are no decorative icons, gradients, or
bullet lists. Figures use direct values, explicit units, and restrained grid lines.
Supporting explanations move to a 300-second suggested spoken script and separate
methodological notes for questions, both embedded in PowerPoint speaker notes.

Native text placement is shared between PDF and PowerPoint. The PDF embeds vector
plots; the editable PowerPoint embeds 300 dpi chart images and preserves editable
text, timelines, and pipeline diagrams. Every slide is rendered at 1920 × 1080;
the complete contact sheet is `presentation/slides_contact_sheet.png`.

The builder checks figure text against figure bounds, native text heights and
overlaps, and final PDF text against slide bounds. Visual review additionally
caught and corrected a collision between the uncertainty plot's axis label and
summary metrics, clarified its median legend, moved the model-freeze annotation
away from its boundary line, and disambiguated two March dates in the opener.
The final renders were reviewed after these corrections.

## Slide-by-slide requirements

| Slide | Visual implementation and principal takeaway | Integrity detail |
| --- | --- | --- |
| 1 | Dominant research question; actual past meet means lead to a pre-event predictive range | Beam row 11757 selected using history and forecasts, not observed forecast error; last four earlier meets shown |
| 2 | Raw archive → audit → audited routines, actual apparatus counts, and large dataset totals | 9,302 women's records minus 760 second vaults, 135 repeated performances, and 15 flagged rows = 8,392; 872 identifiers, 38 meets, four apparatuses; Varna correction annotated |
| 3 | Calendar-scaled expanding training/validation bars, final train/test band, and per-target information-set diagram | Three folds; 3,628 training and 1,094 test routines; September boundary freezes model weights, while each target's event start limits its own features |
| 4 | Dominant horizontal point/interval plot of all seven methods, with elastic net highlighted and 9.7% reduction prominent | Uses existing conditional 95% athlete-cluster intervals. Random forest's slightly lower realized test RMSE does not replace the validation-selected model |
| 5 | Complementary ablation and apparatus panels with identical error scales and direct labels | Ablations tuned separately on identical test rows; apparatus comparisons remain descriptive; tiny feature-set differences are not magnified |
| 6 | Four actual held-out predictive ranges plus a separate cold-start comparison | Nominal 80% ranges, 1.43-point full-test mean width, 84.2% full-test coverage; examples do not estimate coverage. Cold starts use 280 different routines |
| 7 | Three concise, quantitative conclusions and locked procedure → future season | History is useful; pooling/regularization are competitive; forecast uncertainty and cold starts remain substantial |
| 8 | Two-column linked references and concise author/AI contributions | Author's question, motivation, initial plan and direction credited; coding, computation, visualization and drafting assistance retained |

## Source inspection and reproducibility

Before changing the presentation, the current report, analysis code, cleaned
routine data, model matrix, numerical comparison/ablation/subgroup tables,
quantile predictions, cold-start predictions, and previous deck were inspected.
Saved routine-level predictions independently reproduce all seven reported RMSEs.
Every statistical figure is computed from these files; the figure catalog and
`presentation/figures/data_provenance.json` document their origins.

To rebuild in the existing workspace:

```bash
../.venv/bin/python analysis/build_presentation.py
```

Run from `final_proj`; the script also resolves its inputs correctly from another
working directory. Edit `slides_source.json` for slide titles, spoken scripts, and
supporting notes. Edit the Python builder for figure/layout changes. The generated
`layout_source.json` records the shared scene used by both output formats.

The eight-slide limit, author identity, contribution statement, AI-use disclosure,
five-minute timing guide, and request for slides/script without video are retained.
