# Scientific revision plan

Use the immutable Git object `d7f4d65209ddf0943db76c887951a218cfb714de` as v0.1.0. The comparison program runs the archived source and checks all six files from each CPU run against files archived at that commit. CSV floats may differ across interpreters. Report exact byte matches first and use an absolute tolerance of `1e-12` for changed numeric cells with identical other structure.

## First-alert analysis

Use the default 250-case generator, original periodic slots, and 20% and 100% budgets for both validation regimes. First and subsequent metrics use emitted alerts and count false alerts as incorrect. Availability-conditioned accuracy uses true alerts only. Prior availability excludes the current alert. Availability at the decision includes a true origin that is being flagged now. The observed-origin oracle may abstain and is outside the policy ranking. Check first-alert predictions pairwise rather than inferring equality from aggregate scores.

## Model diagnosis

Load the existing `results/al-02/fixture.jsonl` verbatim. It contains 300 publications with 100 examples per action. Run Qwen2.5 0.5B Instruct and SmolLM2 135M on CPU with the original prompt, a request per case, and the five paired closed-loop plans. Reuse exactly the same replay input records for the deterministic controls and both models.

For SmolLM2 135M the prior hypothesis ranking is presentation effects, rule order effects, schema order effects, then feedback artifacts. Diagnose on the same frozen fixture using six fixed variants: original, line breaks alone, numbered lines, reversed rules alone, reversed JSON enum alone, and neutral action labels. The firmware and weights are held fixed within the ablation. Deduplicate identical requests within each variant, report the count, and treat the recovered `source` rate on empty inputs as a descriptive diagnostic. The numbered versus line-breaks pair isolates numbering conditional on a common layout. The rule-reversal and schema-reversal variants change one ordering each. The neutral-label variant changes both label strings shown to the model and the allowed schema strings. No prompt selection or confirmation is based on this fixture.

## Scheduling and recovery

Keep the existing topology settings and the one-factor sweep. The online policy receives one publication's step and visible parent IDs at a time. The evaluator accesses only the current payload after the policy selects it. It keeps ground truth entirely outside this interface. The offline fan-out schedule receives the full plan. The reference budget includes a periodic comparison. Retain the modular DAG as an exploratory extension to the five requested graph shapes.

Report targeted recovery minus local stop in each actual-cost condition and in the original immediate condition. Preserve the shared decision barrier for fixed costs. Report inspection counts, valid work lost, residual invalid versions, task completion and complete recovery. Use the existing stratified scenario bootstrap for paired intervals. The separate [reserved-seed confirmation plan](confirmation.md) retains its original comparisons, settings, margins and seeds.
