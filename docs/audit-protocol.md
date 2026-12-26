# Audit experiment plan

## Attribution and recovery

AL-01 uses the released workload and periodic slots at 20% and 100%. The unit of attribution is the exact origin version. Record the first emitted alert, later alerts, whether any true origin was previously flagged, whether the current alert is itself an origin, and whether any origin is scheduled for inspection at any point in the run. The observed-origin oracle can answer only when a true origin has already been flagged or is being flagged now. It receives ground truth and serves as a ceiling under that restriction. The reporting strata are zero, one, and two or more origins.

The equal-cost recovery comparison buys two, four, or eight periodic inspections during the first half of each scenario. All four policies receive the resulting alerts at a shared decision point after the last scheduled validation. The original immediate-intervention results retain their measured inspection counts. The two designs measure different interventions.

## Model evaluation and prompt variants

AL-02 fixes the development seeds at 107, 131, 173, 197, and 233. Select the majority baseline using their natural class distribution. Use test seeds 307, 331, 373, 397, and 433 and sample without replacement using seed 947 to obtain 100 examples per action from deterministic traces. Both models receive identical roles and parent quantities. Empty inputs repeat across roles by construction. Report accuracy, balanced accuracy, macro-F1, confusion matrices, format errors, action frequencies, and errors by role and temporal quartile. Format failures are errors in the classification scores. Conditional macro scores use the classes present in each reporting slice.

Run the original prompt in interactive mode with five fixed plans, one per scenario family. Also replay those same five plans against Python's inputs to show how the expected-action distribution changes when decisions feed back into the trace. Quantities are computed by the environment and model decisions select operations. Format failures fall back to the Python rule during interactive evaluation.

AL-03 keeps the 300-case fixture fixed. Compare the original prompt, a prompt with three demonstrations, numbered rules, two order permutations, and neutral action labels. Use the same model digests and generation options where available. Original rules and schema preserve the released prompt. The two permutations rotate or reverse the verbal rules and schema ordering. Neutral labels preserve the original rule order and replace the action names with `a`, `b`, and `c`. All variants use the structured JSON response schema. Variants are evaluated as an exploratory ablation with no winner selection or follow-up edits on this fixture. Identical replay prompts may share one inference for the ablation. Export request counts and retain all example-level decisions. There is no claim of independence between repeated fixtures or of a new confirmatory test.

Run the two P0 models first. The extensions are SmolLM2 360M and Qwen2.5 1.5B after the original-prompt diagnostics, then Qwen2.5 3B quantized as a lower-priority extension.

## Workload and information sensitivity

AL-04 compares chain, star, tree, diamond, random DAG, and modular DAG shapes. For each fixed graph, pair a topology-conditioned single fault with a uniformly placed single fault. This holds fault count and topology constant while changing the placement mechanism. Use four agents, 40 publications and a two-step validation delay as the reference settings. Change agent count, publication count or latency one factor at a time around that reference. Inspect at 5%, 10%, 20%, 50%, or 100% as in the released benchmark.

AL-05 compares an offline fan-out schedule, online scheduling with past publications, and online scheduling with missing edges. The number of publications is declared ahead of time. Online policies consume each prefix in order and use a quota per window. They make no revisions to past decisions. Their resulting inspection counts are matched to the offline and periodic schedules.

AL-06 uses synthetic inventory records with field-specific faults and corrections. The simulator tracks full data lineage and exposes only declared observations. Study stale values, invalid units, version mismatches, local-only annotations, partial correction and independent refresh work. Treat outcomes as sensitivity checks of the simulator under new assumptions.
