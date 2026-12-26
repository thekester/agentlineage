# Repeated-trial workflow reliability

The legacy workflow pilot gives each model one deterministic execution per task. This separate exploratory study measures repeated stochastic executions of the same frozen tasks. Each trial starts from the original immutable fixture, asks for the first operation, then supplies the actual first-stage output to the second decision when available. It uses the same operation catalog and exact final-state oracle as the [workflow pilot](workflow-pilot.md). A blocked stage counts as a failed workflow, even when it consumes only one model request.

Before generating responses, build and record the full task list and request-seed schedule. Use two distinct seeds per task-trial, one per stage. Draw seeds without replacement from the local generator and share that schedule across the compared models. Reusing the schedule is a pairing choice across models. Within a model, trials use distinct seeds and start from reset state, with no preceding response or conversational context. Use the same nonzero decoding temperature and CPU settings for every run. The local inference implementation and model identity remain part of the treatment.

For `n` trials with `c` exact successes on one task, estimate `pass^k` as `choose(c, k) / choose(n, k)` for `1 <= k <= n`. Thus two successes in three trials yield `pass^1 = 2/3`, `pass^2 = 1/3` and `pass^3 = 0`. The metric estimates all `k` trials succeeding under repeat sampling. At environment level, give each task equal weight. Validate every scheduled trial before scoring. A duplicated trial, missing outcome or changed seed is an error. Publish each task's success count, the two subset counts and their ratio as well as environment aggregates. [τ-bench, pp. 4–5](https://arxiv.org/abs/2406.12045v1)

## First local run

Use the first two frozen tasks per environment, three trials each, the two previously installed Qwen2.5 builds, temperature 0.7 and schedule seed 6151. This gives 24 model-task-trial combinations and up to 48 model requests. These four reused tasks are a deliberately small integration panel. Report descriptive point estimates for this panel. Inference over unseen workflow templates, model rankings or general repeated-trial reliability requires a wider task panel and more runs. The resulting zero or one estimates can occur with only three samples. The noisy-validator replication uses separate cases and is outside this run.

```powershell
python -m experiments.workflow_reliability --tasks-per-environment 2 --trials 3 --temperature 0.7 --schedule-seed 6151 --output results/workflow-reliability-pilot
```

The output contains the task fixtures, planned request seeds, realized decisions, per-task estimates, per-environment estimates and runtime metadata. Use a new directory for any rerun. [Pilot results](../results/workflow-reliability-pilot/REPORT.md)
