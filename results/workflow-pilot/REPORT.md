# Synthetic Python and CSV workflow pilot

Both local Qwen2.5 builds attempted the same 50 Python and 50 CSV workflows. The 100 workflows use distinct ordered operation pairs within each environment. Each pair changes the fixture at both stages, and swapping the operations changes the output. The run issued 400 local requests on CPU in 725.166 seconds. Ollama reported zero VRAM for both models. [Protocol](../../docs/workflow-pilot.md) · [Fixture](tasks.jsonl) · [Model builds and runtime](metadata.json)

| Environment | Model | Workflows passed | First stage passed | Chosen second operation passes on reference input | Correct actions | Format errors |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Python | Qwen2.5 0.5B | 8/50 | 27/50 | 19/50 | 46/100 | 0/100 |
| Python | Qwen2.5 1.5B | 19/50 | 33/50 | 32/50 | 65/100 | 0/100 |
| CSV | Qwen2.5 0.5B | 0/50 | 7/50 | 3/50 | 10/100 | 0/100 |
| CSV | Qwen2.5 1.5B | 41/50 | 45/50 | 45/50 | 90/100 | 0/100 |

| Environment | Paired size difference in task success, pp [95% interval] | Sample variance of taskwise success difference |
| --- | ---: | ---: |
| Python | +22 [6, 38] | 0.3384 |
| CSV | +82 [70, 92] | 0.1506 |

The CSV floor for Qwen2.5 0.5B came from choosing incorrect operations. All responses in that arm were well formed. The zero empirical variance of its workflow success indicator describes a sample with zero successes. Both models belong to the same family. These descriptive paired intervals use 10,000 bootstrap samples of the 50 task pairs in each environment. Tasks reuse bounded components, and the models compose predefined operations, so the results characterize this synthetic transfer task. [Per-model variance and outcomes](metrics.csv) · [Paired estimates](paired_differences.csv) · [Decisions and outputs](decisions.jsonl)
