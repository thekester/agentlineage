# Retrospective workflow oracle check

The separate reference implementation reproduced every compared historical fixture, intermediate and final answer across **108 task records**. This counts 100 original task records, four integration records and four repeated-trial records. The two latter panels reuse tasks from the original pilot. All **232 recorded model executions** reproduced their first-stage and final-state scores when rescored from the archived outputs. [Method and command](../../docs/workflow-oracle-and-replay.md#independent-execution-and-scoring-paths)

The checks cover the executed fixtures and outcomes in three archives. A targeted regression separately changes a runtime operation and verifies that the fixture and expected answer stay fixed while the incorrect execution fails. This confirms that the two paths can disagree on a defective operation. A shared error in the written specification remains possible.

The audit took 0.036 seconds on Python 3.11.9. [Fixture checks](task_checks.csv) · [Per-execution score checks](decision_checks.csv) · [Input hashes](metadata.json)
