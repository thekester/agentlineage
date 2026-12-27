# How presentation and intervention affect local decisions

**Exploratory results.** Both local Qwen2.5 builds used CPU inference. The archive, new order panel and five-publication recovery experiment have different denominators. [Protocol and reproduction commands](exploratory-workflows.md) · [Limits](limitations.md)

## Archived CSV pilot

On the original 50 tasks, Qwen2.5 0.5B chose `normalize_code` 93 times and `drop_first` seven times. Only three of the 100 requests called for `normalize_code`. We checked the recorded tasks, catalog, outputs and exact scores against the current execution and reference paths.

| Selector | First choice | Mean position | Entropy (bits) | Correct operations | Exact final states |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.5B | 93/100 | 1.70 | 0.366 | 10/100 | 0/50 |
| 1.5B | 4/100 | 9.61 | 3.779 | 90/100 | 41/50 |
| First displayed | 100/100 | 1.00 | 0 | 3/100 | 0/50 |

Both orderings started with the same operation. The archive alone cannot identify the effect of position. [Distributions](../results/position-archive/distributions.csv) · [Stage metrics](../results/position-archive/metrics.csv)

## Paired order experiment

We made 256 fresh requests on four reused CSV tasks, with eight arms, two stages, two modes and two models. All returned valid choices. The first-displayed control made another 128 decisions without inference. Each cell below describes eight isolated requests. The same choice can count in several columns.

![Isolated choices by prompt order, schema order and identifiers](../results/position-scores/isolated.png)

Reversing the prompt catalog alone changed **8/8** isolated decisions for 0.5B. It chose the new first operation three times. Four of eight choices were correct, up from zero. Reversing the enum alone changed **0/8** isolated choices. Changing only identifiers between G and H changed 6/8 choices. These observations show sensitivity to presentation on this panel. They do not establish an unconditional first-option rule.

For 1.5B, reversing the prompt alone changed 3/8 isolated decisions, raising accuracy from 5/8 to 8/8. Reversing the enum alone changed none. Five of the eight target operations across these tasks were either `sort_cents` or `sort_units`. Performance on these four tasks cannot estimate the effect across the full catalog.

| Interactive final states | A | B | C | D | E | F | G | H |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5B, out of 4 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| 1.5B, out of 4 | 2 | 4 | 2 | 4 | 3 | 2 | 3 | 3 |

In interactive mode, reversing only the enum changed one 0.5B response. The second decision can observe a different first-stage output. Run-to-run variability also limits interpretation of a single changed response. [Schedules](../results/position-panel/schedule.jsonl) · [Decisions](../results/position-panel/decisions.jsonl) · [Stage and task scores](../results/position-scores/metrics.csv) · [Paired changes](../results/position-scores/paired.csv) · [Action distributions](../results/position-scores/distributions.csv)

### Did the chosen operation move with its slot?

This retrospective check uses the [same four tasks](exploratory-workflows.md#additional-retrospective-checks). Compare the original presentation with prompt reversal under the original schema. All eight selected operations moved in the catalog for each selector. The middle item would have stayed fixed and would have been uninformative.

| Selector | Kept the operation | Chose the new occupant of its old slot | Chose a different operation elsewhere |
| --- | ---: | ---: | ---: |
| First displayed | 0 | 8 | 0 |
| Qwen2.5 0.5B | 0 | 3 | 5 |
| Qwen2.5 1.5B | 5 | 0 | 3 |

For 0.5B, the three choices that kept the slot were all `reset_refund_units`. The other five were `sort_units` or `sort_cents`. Both models repeated the same decoded first-stage choice in all 32 comparisons per model between isolated and interactive runs with identical first inputs. Those pairs reuse four fixtures across eight arms. They give a narrow check of repeatability. They cannot rule out variability on other inputs or measure the effect of order in isolation from all runtime effects.

[Isolated comparisons](../results/position-diagnostics/isolated_contrasts.csv) · [Repeated requests](../results/position-diagnostics/stage_one_repeats.csv) · [Target position coverage](../results/position-diagnostics/target_positions.csv) · [Interpretation and sources](related-work.md#position-and-action-identifiers)

## Recovery after model-generated errors

The four roles produced 24 uninterrupted traces from two primary tasks per environment, three trials and two models. Of 120 decisions, 63 chose a different operation than requested. Another 17 chose the requested operation on an input that led to an incorrect state. The first publication triggered 17 alerts in 24 checks. Every policy used the same single actual inspection per trace.

The table reports mean completion and mean residual invalid publications in **offline replay**. Each pair of values covers six traces. Completion credits exact active deliverables at steps 4 and 5 equally.

| Policy | Python 0.5B | CSV 0.5B | Python 1.5B | CSV 1.5B |
| --- | ---: | ---: | ---: | ---: |
| Local | 0% / 2.00 | 0% / 2.00 | 0% / 2.33 | 83.3% / 0.33 |
| Local + descendants | 0% / 0.33 | 0% / 0.00 | 0% / 1.00 | 66.7% / 0.33 |
| Withdraw only | 0% / 3.33 | 0% / 4.00 | 25% / 2.67 | 91.7% / 0.50 |
| Targeted | 0% / 1.67 | 0% / 2.00 | 25% / 1.33 | 75% / 0.50 |

In the 0.5B CSV runs, stopping intake and withdrawing descendants eliminated every active publication. That explains the zero residuals and zero completion. In the 1.5B CSV runs, steps 2 and 5 could still be correct despite a faulty first publication. Removing them could therefore reduce completion.

The interactive subset used the first primary task per environment. It required 90 fresh requests after the barrier, bringing the recovery experiment to **210 model calls**. The disk audit reproduced 24 uninterrupted, 96 offline and 48 interactive outcomes. Across the 48 matched interactive and offline comparisons, 12 of 90 jointly accepted downstream choices changed. Two comparisons changed completion, both under withdraw-only.

- In Python task 01, trial 1, 0.5B switched from `invert` to the requested `halves` at step 4. Completion rose from zero to one of two deliverables.
- In CSV task 01, trial 2, 1.5B switched from `line_total` to `add_fee` at step 3. The next agent still chose `sort_cents` and produced an incorrect deliverable. Completion fell from two to one.

The comparisons reuse prefixes and inference seeds. Different visible publications and runtime variability can both change choices. The sample supports inspection of individual mechanisms, with no ranking claim for independent tasks. [Trial schedule](../results/model-recovery-panel/schedule.jsonl) · [Journals](../results/model-recovery-panel/journals.jsonl) · [Outcomes](../results/model-recovery-panel/outcomes.csv) · [Summary](../results/model-recovery-panel/summary.csv) · [Matched comparisons](../results/model-recovery-audit/paired_trials.csv)
