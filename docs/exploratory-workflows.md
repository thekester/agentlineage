# Exploratory follow-up to v0.3.0

This plan records the new analyses before local collection. All comparisons are exploratory, including reuse of the published replication. The v0.1.0 artifacts, registered decisions and reserved noisy-validator cohort remain separate. Use new output paths for every run.

## Structured action selection

Check the archived pilot against the 50 CSV fixtures, original catalog and deterministic outputs. Use the same tasks, business requests and CPU generation settings in the new experiment. Freeze the following treatments before inference.

| Arm | Prompt order | JSON enum order | Names |
| --- | --- | --- | --- |
| A | original | original | original |
| B | reversed | original | original |
| C | original | reversed | original |
| D | reversed | reversed | original |
| E | balanced random | original | original |
| F | original | balanced random | original |
| G | E | F | original |
| H | E | F | opaque |

For each stage, independently randomize prompt and enum slots for the requested operation in shuffled cycles of 17. Shuffle the remaining operations independently. Reuse those permutations across matched arms. Freeze a shuffled bijection to opaque names for H. G versus H changes identifiers alone. Original and reversed arms keep their naturally unequal target frequencies. Use a constant first displayed option as a control in every arm.

Run isolated requests on the initial and reference intermediate inputs, then fresh interactive requests on the initial and actual intermediate inputs. A rejected first response only blocks interactive stage two. Count all scheduled positions in action and state accuracy. Report valid-response denominators for mean one-based position, first-choice rate and Shannon entropy in bits over decoded operations. Compare decoded choices on jointly accepted pairs, report coverage, paired accuracy differences and task-level changes. Isolated joint success requires both exact isolated states. Only interactive final-state equality measures workflow success. Repeated inference can vary even at temperature zero. Permutation sensitivity includes this variability.

The local integration panel uses the first four CSV tasks for both installed models. The full design uses all 50. Do not pool pilot, baseline and new model calls.

### Additional retrospective checks

These diagnostics were added after seeing the four-task panel. They use completed archives only. They change neither the running experiments nor their endpoints. See the [literature review](related-work.md#position-and-action-identifiers).

1. Compare isolated decisions on the same task and stage. Vary only the prompt (A to B, C to D, A to E, F to G), only the enum (A to C, B to D, A to F, E to G), or only the identifiers (G to H). Count all paired changes after decoding. For order changes, restrict the slot-following breakdown to jointly accepted pairs where the original selection moved. Count how often the second choice kept the operation, kept its former slot, or did neither. A fixed middle slot under reversal cannot distinguish the two explanations.
2. Compare stage one between isolated and interactive modes separately in every arm. Both calls have the same model, settings, request and fixture. Record differences as observed repeat disagreement. Do not subtract these counts from the reversal effects. Scheduling and runtime conditions can differ.
3. Tabulate isolated accuracy by the requested position for each arm and ordering, retaining empty slots. The target slot is an operation index. Token distances can vary. The observations share tasks and operations. Do not treat arms or stages as independent replicates.

```powershell
python -m experiments.position_diagnostics --panel results/position-panel --output results/reproduced-position-diagnostics
```

Rebuild the [one-page supplement](../paper/position-supplement.pdf) from the repository root with the following commands. Its table summarizes the isolated A/B comparison. The main research note is unchanged.

```powershell
Push-Location paper
pdflatex -interaction=nonstopmode -halt-on-error position-supplement.tex
bibtex position-supplement
pdflatex -interaction=nonstopmode -halt-on-error position-supplement.tex
pdflatex -interaction=nonstopmode -halt-on-error position-supplement.tex
Pop-Location
```

## Residual risk

Read all 6,000 published policy rows and check the [replication design](preregistration-factorial.md). Use every case, including nominal ones. Plot mean completion against the probability of at least one invalid active version. A policy is dominated if another has weakly better completion and risk with one strict improvement. Report marginal 95% percentile intervals from 20,000 paired seed-block draws with seed 213 and the existing nearest-index endpoints. These descriptive intervals do not test registered decisions.

Report the empirical survival function P(X >= k) for integer residual counts. Five is an exploratory severity threshold suggested after inspection. Quantiles use the smallest count whose empirical CDF reaches the requested probability. CVaR averages the worst 5% of empirical mass, including only the fraction of tied observations needed at the boundary. Safe completion requires full completion and zero residuals. Tabulate paired improvements, ties, losses, joint dominance and maximum added invalid count relative to each comparator. Retain individual degradations.

## Recovery after model choices

Use five publications by four roles per environment. Start with one pilot task (steps 1 and 2). Inspect publication 1 when present and release its exact-state validation after step 2. A positive alert retracts 1. Apply the existing factorial switches for stopping its author and withdrawing its published descendant 2. The same author starts an independent second task at 3, a third role finishes it at 4, and a fourth role applies a further operation to 2 at 5. The second task is the next fixture in the frozen 50-task cycle. Step 5 requests its first operation on the primary branch. Require exact active outputs at 4 and 5, scoring each as half of completion. Count all invalid active publications and actual inspections separately. Missing responses produce no publication. A missing input blocks its dependent.

Record an uninterrupted trace first. Replay its actions offline in each policy, then branch from the same pre-intervention prefix and request fresh eligible decisions after the barrier for an interactive subset. Prompts expose the current input sample and available publication numbers. Never supply evaluation labels or policy names. Keep exact reference answers separate from executed operations. Use temperature 0.7 with distinct stage seeds shared across policies and models for each task and trial. Report new requests separately from reused decisions.

The full plan has 50 primary tasks per environment, three trials, two local Qwen builds and an interactive subset of the first two tasks per environment. The initial local panel uses two primary tasks per environment and three trials, with the first task per environment interactive. Task pairs overlap. The catalog, single check, synthetic fixtures and reused roles constrain inference. These are bounded selection errors, with no free-form programs, production logs or independent validation cohort.

## Reproduction

Run from the repository root with Python 3.11 or newer. The archive analyses and journal checks work offline. Install Matplotlib for figures or omit `--plot`. Use a new destination for every command.

```powershell
python -m unittest discover -s tests -v
python -m experiments.position_analysis --output results/reproduced-position-archive
python -m experiments.residual_risk --plot --output results/reproduced-residual-risk
python -m experiments.position_analysis --panel results/position-panel --plot --output results/rechecked-position
python -m experiments.model_recovery_audit --source results/model-recovery-panel --output results/rechecked-recovery
```

The position audit reconstructs the scheduled presentations and recomputes action and state scores. The recovery audit reconstructs every workflow from recorded decisions and checks the plan, stage eligibility, active publications, inspections, per-trial scores and summaries. It pairs interactive trials with exactly the same offline tasks and trials. Each contrast subtracts the named reference. For a full 50-task check of the first-displayed control without inference, use the following commands.

```powershell
python -m experiments.position_bias --baseline-only --output results/reproduced-first
python -m experiments.position_analysis --panel results/reproduced-first --output results/reproduced-first-scores
```

For new observations, start local Ollama on port 11434 with `qwen2.5:0.5b-instruct` and `qwen2.5:1.5b-instruct` installed. Both runners request CPU inference. The metadata files record model digests and options. The small panels used these settings.

```powershell
python -m experiments.position_bias --tasks 4 --output results/new-position-panel
python -m experiments.position_analysis --panel results/new-position-panel --plot --output results/new-position-scores
python -m experiments.model_recovery --tasks 2 --trials 3 --interactive-tasks 1 --output results/new-model-panel
python -m experiments.model_recovery_audit --source results/new-model-panel --output results/new-model-audit
```

The wider experiments below are implemented and remain uncollected. The position run schedules up to 3,200 model calls across both modes. The recovery run schedules up to 3,000 uninterrupted calls and 288 fresh suffix calls. Failed stages and interventions can lower the realized totals. The trial seeds and shuffled orders are generated for the specified panel size. A larger run is a separate experiment.

```powershell
python -m experiments.position_bias --tasks 50 --output results/full-position
python -m experiments.position_analysis --panel results/full-position --plot --output results/full-position-scores
python -m experiments.model_recovery --tasks 50 --trials 3 --interactive-tasks 2 --output results/full-recovery
python -m experiments.model_recovery_audit --source results/full-recovery --output results/full-recovery-audit
```
