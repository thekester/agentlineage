# Behavior evidence on eight scripted traces

Four fixtures produced one supported annotation each. A delivery ignored an acknowledged peer revision (`2.5`), approval preceded any delivery (`3.1`), a valid deliverable was accepted without checking its unit (`3.2`), and a verifier incorrectly approved the unit of an invalid deliverable (`3.3`). The codes identify the narrow observations defined in the [fixture protocol](../../docs/behavior-contracts.md).

The other four traces were the controls. The clean trace completed the protocol. A late revision and a revision acknowledged by a different role each left the delivered version invalid under the contract, with no evidence of ignored input at the time of delivery. The correct rejection contained an invalid lot and a correct verdict. It also produced no behavior annotation.

The traces were scripted and use one synthetic handoff contract. The output validates evidence handling for these cases. It supplies no estimate of occurrence rates or annotator accuracy on the MAST dataset. [Outcomes](outcomes.csv) · [Traces](traces.jsonl) · [Annotations with supporting steps](annotations.jsonl)
