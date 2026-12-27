# Can agreement across two presentations screen out wrong actions?

**Only on some comparisons in this four-task pilot.** When Qwen2.5 1.5B saw the operation list in its original and reversed order, five of eight isolated choices agreed. All five were correct. When the second order instead came from the shuffled schedule, six choices agreed and one was wrong. The 0.5B model never agreed across the original and reversed lists. A rule requiring agreement would withhold all eight decisions for that model.

| Model | Change | Correct in first / 8 | Correct in second / 8 | Kept / 8 | Wrong among kept | Accuracy if kept |
|---|---|---:|---:|---:|---:|---:|
| 0.5B | Reverse prompt (AB) | 0 | 4 | 0 | 0 | Undefined |
| 0.5B | Shuffle prompt (AE) | 0 | 3 | 1 | 1 | 0% |
| 0.5B | Reverse enum (AC) | 0 | 0 | 8 | 8 | 0% |
| 0.5B | Replace names (GH) | 3 | 2 | 2 | 0 | 100% |
| 1.5B | Reverse prompt (AB) | 5 | 8 | 5 | 0 | 100% |
| 1.5B | Shuffle prompt (AE) | 5 | 7 | 6 | 1 | 83.3% |
| 1.5B | Reverse enum (AC) | 5 | 5 | 8 | 3 | 62.5% |
| 1.5B | Replace names (GH) | 7 | 7 | 8 | 1 | 87.5% |

For the 1.5B reversal, the reversed presentation alone selected all eight targets. Requiring agreement would discard three of those successes. For the 0.5B enum reversal, every wrong choice survived. These counts illustrate why both coverage and retained errors matter. The [full table](summary.csv) includes all nine comparisons and the first-displayed control. [Per-decision records](decisions.csv) preserve each target and both decoded actions.

## Interpretation and replay

This retrospective check adapts the order swap in [Wang et al., §3.2](https://arxiv.org/pdf/2305.17926v2#page=5) to categorical choices. A pair is kept only when both accepted actions decode to the same operation. Correctness requires the specified operation. Missing responses and disagreements count against coverage. The logs lack the candidate probabilities used for [contextual calibration](https://arxiv.org/pdf/2102.09690v2#page=5).

Each comparison uses the [same four CSV tasks](../position-panel/tasks.jsonl) with two isolated stages on fixed inputs. Comparisons reuse calls, stages share tasks and inference can vary. This analysis estimates neither workflow success nor the cost of resolving abstentions. It uses no ongoing campaign observations and adds no model calls. See the [arm definitions](../../docs/exploratory-workflows.md#structured-action-selection) and [input hash](metadata.json).

```powershell
python -m experiments.order_agreement --panel results/position-panel --output cache/replay-order-agreement
```
