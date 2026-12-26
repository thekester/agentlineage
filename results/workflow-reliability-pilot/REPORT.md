# Exploratory repeated-trial workflow pilot

The two installed Qwen2.5 builds each attempted the same two Python and two CSV tasks three times, on CPU, at temperature 0.7. Each trial began from the frozen original task fixture. The models shared the request-seed schedule, with separate seeds for the two stages and distinct seeds across trials. All 24 planned workflows ran. They made 48 actual model requests in 46.596 seconds on Python 3.11.9. [Protocol and exact command](../../docs/workflow-reliability.md) · [Model identities and runtime](metadata.json)

| Model | Environment | Successful trial outcomes | `pass^1` | `pass^2` | `pass^3` |
| --- | --- | ---: | ---: | ---: | ---: |
| Qwen2.5 0.5B | Python | 0/6 | 0.00 | 0.00 | 0.00 |
| Qwen2.5 0.5B | CSV | 0/6 | 0.00 | 0.00 | 0.00 |
| Qwen2.5 1.5B | Python | 3/6 | 0.50 | 0.50 | 0.50 |
| Qwen2.5 1.5B | CSV | 3/6 | 0.50 | 0.50 | 0.50 |

Within each model and task, the final pass/fail outcome was the same in all three trials. In each environment the 1.5B build passed one task three times and failed the other three times. This accounts for the flat estimates over `k` in this panel. The sample covers four reused task fixtures and three trials per model and task. A zero estimate here means zero successful trial subsets were observed. The result gives no interval or model-ranking claim across unseen workflows. [Per-environment estimates](environment_reliability.csv) · [Per-task subset counts](task_reliability.csv) · [Frozen request seeds](trial_schedule.csv) · [Individual decisions](decisions.jsonl)
