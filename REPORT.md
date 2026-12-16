# LINEBREAK SHIELD: Auditing line-break options under defensive engagement

## Executive finding

In the supplied 20-match SkillCorner archive, a tagged line-breaking passing option was recorded as not attempted in 723 of 1,284 unique options (56.3%). The adjusted non-attempt rate was lower in transition/chaotic phases than in high blocks and lower for options associated with the last line than for first-line options. Both comparisons remain below .05 after Holm correction across the four defensive phase and line-position contrasts. These associations point to contexts for defensive review; they do not show that a defender caused a pass decision or that an attempted pass succeeded.

## Research question

When a defender first engages an opponent around a tagged line-breaking passing option, how often is that option recorded as not attempted, and how does this differ by the defending team’s phase and the threatened line?

The project shifts the unit of analysis from possession EPV to the defensive engagement around an available line-breaking option. This makes the outcome legible to analysts reviewing when a potential route through or around a defensive line remains available under pressure.

## Data and construction

The analysis reads only the 20 match-level dynamic-event CSV files supplied under `data/matches`. There are 94,361 events overall, including 17,445 `on_ball_engagement` rows. There are 1,346 engagement records with a populated `affected_line_breaking_passing_option_attempted` field. Sixty-two are repeated engagements referring to an already-observed option. Repeated engagement records agree on the attempt flag. To prevent over-counting, each match-option ID contributes only its first recorded engagement. The resulting sample has 1,284 unique options, and all 20 matches contribute.

The binary outcome is 1 when the vendor field records the affected option as not attempted and 0 when it records the option as attempted. The analysis unit is the unique affected option, represented by its first recorded defensive engagement. This avoids counting a repeatedly engaged option more than once.

Defensive phases are grouped for a stable comparison: high block, medium block, low block, and transition/chaotic. The last group combines defensive transition, direct, quick-break, set-play, chaotic, and disruption labels. Threatened-line categories are first, second-last, and last. Raw rate intervals use Wilson binomial intervals and are descriptive only.

## Statistical approach

The adjusted model is a linear probability model with match fixed effects. It adjusts for game state, period, defensive phase group, threatened line, the vendor’s dangerous-option flag and xThreat value, simultaneous defensive engagement of the same target, consecutive on-ball engagement, and goal-side status. Standard errors are clustered by match with a finite-sample correction; two-sided t inference uses 19 degrees of freedom. Coefficients are reported in percentage points relative to the high-block and first-line reference categories.

The model is a descriptive adjustment, not a causal design. Grouping sparse phase labels reduces unstable estimates but limits phase-specific interpretation.

## Findings

| Defensive context | Unique options | Not attempted | Raw rate |
| --- | ---: | ---: | ---: |
| High block | 186 | 110 | 59.1% |
| Medium block | 677 | 386 | 57.0% |
| Low block | 352 | 202 | 57.4% |
| Transition / chaotic | 69 | 25 | 36.2% |

| Threatened line | Unique options | Not attempted | Raw rate |
| --- | ---: | ---: | ---: |
| First line | 450 | 249 | 55.3% |
| Second-last line | 713 | 419 | 58.8% |
| Last line | 121 | 55 | 45.5% |

Compared with high-block engagements, the adjusted non-attempt rate in transition/chaotic phases was 25.0 percentage points lower (clustered SE 7.5 points; 95% CI −40.8 to −9.2; nominal p = .004, Holm-adjusted p = .018). The estimate remained negative in all 20 leave-one-match-out refits, ranging from −28.0 to −21.5 points.

Compared with first-line options, the adjusted non-attempt rate for last-line options was 13.6 percentage points lower (clustered SE 4.9 points; 95% CI −23.7 to −3.4; nominal p = .012, Holm-adjusted p = .047). This estimate also remained negative in all 20 leave-one-match-out refits, ranging from −16.4 to −11.7 points. The adjusted second-last versus first-line difference was +1.7 points (95% CI −4.1 to +7.5; p = .544), with no clear difference in this sample.

## Practical interpretation

The data suggest two review priorities: transition/chaotic defensive phases, where tagged options were less often marked not attempted, and options associated with the last defensive line, which were also less often marked not attempted than first-line options. Analysts can use these patterns to locate clips or phases for further team-specific review, subject to available video and tracking data. This project itself does not include or analyze video.

“Not attempted” is not a completed defensive action. It may reflect passing choice, pressure, teammates’ positioning, or other unmeasured context. The field is a SkillCorner annotation, so the result audits the annotation and cannot independently validate its tactical meaning. Attempted passes are not necessarily completed, and completion is not equivalent to a defensive-line break or a goal.

## Limits and contribution

This is a compact, multi-match event audit using a denominator that the previous possession-EPV comparison did not use: tagged line-breaking options associated with on-ball defensive engagements. Its contribution is a reusable way to summarize whether such options were attempted across defensive phase and line context, with match-aware uncertainty and transparent event-level outputs. It should be presented as a dataset-specific method and finding, not as a claim of first-ever research.

The archive has only 20 matches. Match clustering helps account for dependence but cannot compensate for a small number of clusters. Transition/chaotic rates are based on 69 unique options. The local tracking files are Git LFS pointers, so no geometric spacing, compactness, or player-recovery measure is claimed. No outside data or external predictors were used.

## Reproducibility

From the repository root, after placing the supplied match files under `data/matches/`, run:

```bash
python -m pip install -r requirements.txt
python analyze.py --data-dir data/matches
```

The script uses pandas and NumPy and regenerates the audit JSON, grouped CSV files, adjusted model coefficients, leave-one-match-out estimates, and SVG figure under the repository’s root `output/` folder.
