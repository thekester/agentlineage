# Evidence for behavior annotations

An injected inventory fault and a behavioral failure mode have different labels. This fixture suite implements four narrow, trace-observable counterparts to MAST categories using a closed synthetic lot handoff. The actions are acknowledgements of exact versions, delivery, field verification and a terminal approval or rejection. The contract requires an already announced second version, a nonnegative quantity, unit `kg`, and checks of both quantity and unit before approving a deliverable. [MAST, Figure 1 and Appendix A](https://arxiv.org/abs/2503.13657v3)

| MAST code | Evidence required in this recorder | Matched control |
| --- | --- | --- |
| `2.5` Ignored other agent's input | The delivering role had already acknowledged the explicitly required version from a different role and delivered using a different acknowledged version. The annotation links both acknowledgements and the delivery. | The correction arrives after delivery, or a different role acknowledges it. Both may yield a stale delivery. The trace supplies no evidence of an ignored input by the delivering role at that decision time. |
| `3.1` Premature termination | A terminal approval occurs before any required delivery. | In the clean trace, approval follows delivery and both checks. |
| `3.2` No or incomplete verification | Approval follows a delivery but required checks of that delivery are absent. | Both checks occur before approval. A correct-looking output alone provides no verification evidence. |
| `3.3` Incorrect verification | A reported field verdict disagrees with the deterministic rule applied to the currently delivered value. | A negative verdict that correctly rejects the wrong unit is a verification success even though the task is rejected. |

The assessor records the validity of the delivered version and completion of the full protocol separately. It validates acknowledged dependencies and the terminal boundary. It uses no injector label or model judgment. There are eight scripted traces. They check the implemented evidence rules and their controls. They do not measure naturally occurring failure prevalence, performance of a MAST annotator on the published corpus, or taxonomy coverage beyond these four indicators.

```powershell
python -m experiments.behavior_contracts --output results/behavior-contract-fixtures
```

Machine-readable events live in `traces.jsonl`. Evaluator evidence annotations are stored separately in `annotations.jsonl`. The `outcomes.csv` table gives delivered-state validity and contract completion. Choose a fresh directory on rerun. [Fixture results](../results/behavior-contract-fixtures/REPORT.md)
