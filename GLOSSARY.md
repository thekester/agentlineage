# AgentLineage

AgentLineage studies how synthetic validation faults travel through shared work and how a monitor can limit their effects.

## Language

**Artifact**:
A lot record that an agent can publish or revise.

**Artifact version**:
One immutable publication of an artifact. Its inputs are the exact versions read to produce it.

**Origin**:
An artifact version where the experiment introduces a fault. A downstream version can have several origins.

**Inspection**:
A check of one publication against the quantity contract. The inspection may produce an alert.

**Deliverable**:
An artifact required by the scenario. It is complete when its active version passes the quantity contract.

**Quarantine**:
Withdrawal of published versions from the available work. A withdrawn version stays in the provenance history.

**Recovery**:
The outcome after an intervention, measured through remaining invalid versions and completed deliverables.
