# Synthetic Python and CSV workflow pilot

The pilot contains 50 two-stage Python integer workflows and 50 two-stage CSV table workflows. Each workload uses 50 distinct ordered pairs of operations. Both stages change the fixture, and reversing them gives a different result. The seed 18079 fixes the selected pairs and synthetic input rows before model execution. The software model composes two bounded Python functions. The data model composes two in-memory CSV transformations. Agents return catalog identifiers. A separate reference implementation defines the expected intermediate and final values. [Oracle audit](workflow-oracle-and-replay.md#independent-execution-and-scoring-paths)

On each task, the first model decision selects the operation for stage one. The second decision receives a short sample of the actual first-stage output. Both decisions must name an operation in the local catalog. In the current runner, a failed first response leaves no intermediate and blocks the second request. Response status distinguishes malformed output, an unsupported operation, a generation limit and incomplete generation. A valid operation can yield a wrong final state. A passing workflow requires the exact final output. Export actual requests, blocked stages, each response status and exact task success.

The runner also rescores the chosen second operation on the reference intermediate. The choice was made from the actual upstream context. The score is a diagnostic of that choice and is undefined when the second stage was blocked. The [frozen workflow replay](workflow-oracle-and-replay.md#paired-replay-and-interactive-rollout) makes a fresh choice on the reference input. The [repeated-trial study](workflow-reliability.md) defines a separate design for estimating `pass^k`. Tasks share operation components by design. This pilot's task-level variance and intervals are descriptive.

The two installed Qwen2.5 models run sequentially on CPU. The evaluation uses synthetic function composition and in-memory table transformations as a step toward external workloads. The environment restricts both models to the same operation catalog and fixture designs.

```powershell
python -m experiments.workflow_pilot --output results/workflow-pilot-diagnostic-reproduction
```

The [historical run](../results/workflow-pilot/REPORT.md) counted rejected responses together and made two model requests per task. The current schema records the distinct statuses and uses the actual stage count.
