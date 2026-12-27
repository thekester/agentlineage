# Reading guide for AgentLineage

The 22 papers fall into three groups. Eight address agent behavior or prompt design, five inform how we assess evidence, and nine concern training or weight analysis. Links identify the exact preprint revisions reviewed. The examples below use local synthetic data. None of the external benchmarks supplied the observations in these studies.

## What changes a decision?

| Paper | Design choice | What the comparison can establish |
| --- | --- | --- |
| [Large Language Models are not Fair Evaluators](https://arxiv.org/abs/2305.17926v2), §§2.2, 3.2 | Compare the same decision in both orders. | The [isolated comparisons](../results/position-diagnostics/isolated_contrasts.csv) distinguish changing a choice from keeping the previous slot. |
| [Lost in the Middle](https://arxiv.org/abs/2307.03172v3), Figures 5 and 7 | Record where the requested option occurs, including empty slots. | [Accuracy by target rank](../results/position-diagnostics/target_positions.csv) describes a short operation list. The pilot has too few targets to estimate a long-context retrieval curve. |
| [Calibrate Before Use](https://arxiv.org/abs/2102.09690v2), §§4–5 | Keep semantic targets fixed when changing identifiers. | [G versus H](exploratory-workflows.md#structured-action-selection) measures name sensitivity. The logs lack candidate scores for contextual calibration. |

The [agreement analysis](../results/order-agreement/REPORT.md) counts how many decisions would survive a requirement to choose the same action twice and how many of those decisions would still be wrong.

## Which event matters for task success?

| Paper | Application and boundary |
| --- | --- |
| [Which Agent Causes Task Failures and When?](https://arxiv.org/abs/2505.00212v3), §§2–3 | [Controlled repair](literature-audit.md#controlled-repair-protocol) tests whether correcting an origin would restore a task. A wrong action can leave the final output correct. |
| [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657v3), §4 | The [behavior fixtures](behavior-contracts.md) require trace evidence for a failure category. A repeated action alone does not demonstrate a coordination failure. |
| [AgentBench](https://arxiv.org/abs/2308.03688v3), §§2–3 | [Recovery journals](../results/model-recovery-panel/journals.jsonl) distinguish a blocked stage from a requested decision, and record which publications were visible before a choice. |
| [AgentDojo](https://arxiv.org/abs/2406.13352v3), §3 | Measure successful deliverables and residual state independently. [Safe completion](../results/residual-risk/REPORT.md) is their conjunction. The inventory contract measures synthetic invalidity. |
| [τ-bench](https://arxiv.org/abs/2406.12045v1), pp. 4–5 | [Repeated workflow reliability](workflow-reliability.md) estimates all-trial success. A comparison of policies sharing a prefix is paired and does not provide independent repeats. |

## How much evidence does a comparison provide?

| Paper | Check in AgentLineage |
| --- | --- |
| [Accounting for Variance in Machine Learning Benchmarks](https://arxiv.org/abs/2103.03098v1), §§2–3 | Separate fixture, decoding and presentation. [Stage-one repeats](../results/position-diagnostics/stage_one_repeats.csv) reuse the same request and seed. |
| [Deep Reinforcement Learning at the Edge of the Statistical Precipice](https://arxiv.org/abs/2108.13264v4), Figures 6–7 | Inspect the [residual distribution](../results/residual-risk/exceedance.csv). Resample independent generator blocks for paired comparisons. Four reused CSV tasks warrant descriptive counts. |
| [The Benchmark Lottery](https://arxiv.org/abs/2107.07002v1), Figure 1 | [Break down the family mix](research-methodology.md#worked-review-of-the-benchmark-mix). The four CSV tasks emphasize sorting operations. |
| [Leakage and the Reproducibility Crisis in ML-based Science](https://arxiv.org/abs/2207.07048v1), §§2–3 | Keep evaluator labels out of monitoring inputs. The first four tasks recur in the 50-task workflow panel, so a larger panel still overlaps prior observations. |
| [A Step Toward Quantifying Independently Reproducible Machine Learning Research](https://arxiv.org/abs/1909.06674v1), §2 | Recomputing results from logged decisions checks consistency. The [reference implementation](workflow-oracle-and-replay.md) shares a maintainer and operation specifications with the runner. |

## Training and weight analysis

These nine references are useful for a separate study of training history. The deployed Qwen digests identify builds. They do not provide the training trajectories, corpus accounting or weight-level measurements needed to test these questions.

| Question | Papers |
| --- | --- |
| How do loss, model size, token count and data reuse interact? | [Scaling Laws for Neural Language Models](https://arxiv.org/abs/2001.08361v1) · [Training Compute-Optimal Large Language Models](https://arxiv.org/abs/2203.15556v1) · [Scaling Data-Constrained Language Models](https://arxiv.org/abs/2305.16264v5) |
| Which training resources and parameterizations support comparisons across scales? | [Pythia](https://arxiv.org/abs/2304.01373v2) · [TinyStories](https://arxiv.org/abs/2305.07759v2) · [Tensor Programs V](https://arxiv.org/abs/2203.03466v2) |
| What can a predictor learn from checkpoints or populations of weights? | [Predicting Neural Network Accuracy from Weights](https://arxiv.org/abs/2002.11448v4) · [Model Zoos](https://arxiv.org/abs/2209.14764v1) · [Neural Functional Transformers](https://arxiv.org/abs/2305.13546v1) |
