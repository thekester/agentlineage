# Related work

AgentLineage studies whether the version history available at inspection time helps a monitor locate injected faults and preserve valid work at a fixed inspection cost. The references below inform the benchmark design and the interpretation of its measurements.

## Failure modes and attribution

**MAST** groups 14 failure modes into system design, inter-agent misalignment, and task verification. AgentLineage's inventory families specify data and validation conditions. A separate scripted handoff suite checks four behavior criteria from the trace. For ignored input, require evidence that the delivering role acknowledged the instructed peer revision before delivering with an older version. Late and other-recipient acknowledgements serve as controls. [Cemri et al., Figure 1 and Appendix A, arXiv v3](https://arxiv.org/abs/2503.13657v3) · [Behavior fixtures](behavior-contracts.md)

**Who&When** annotates a responsible agent and a decisive error step from failure logs. Its formal target is an error whose correction, under a specified intervention, turns task failure into success. If several steps qualify, the paper selects the earliest as the principal cause. AgentLineage retains exact origin scoring for alerted artifacts and adds a controlled repair audit that recomputes outcomes after removing specified injections. The audit reports author hits, exact origins and decisive steps separately. It keeps all singleton repairs and identifies failures requiring a joint repair. [Zhang et al., §§2–3, arXiv v3](https://arxiv.org/abs/2505.00212v3) · [Repair protocol](literature-audit.md#controlled-repair-protocol)

Yu and Cui define the origin as the agent and program version that introduced observed behavior into a code lineage. AgentLineage uses the same level of version specificity for a controlled inventory simulation. The present experiments assume explicit version dependencies and track injected fault origins. [Origin Attribution for Unsafe Behavior in Self-Evolving Multi-Agent Coding Systems](https://arxiv.org/abs/2610.17488)

CASPIAN studies detection and attribution in streams of multi-agent events. The offline, online and partial comparison in AgentLineage isolates a simpler design choice about when dependency information becomes available. [CASPIAN](https://arxiv.org/abs/2605.19240)

## Environment construction and repeated evaluation

**AgentBench** defines interactive evaluations through environment state, observations, actions, transitions, and task rewards. Its termination categories distinguish malformed responses, unsupported actions, and evaluation limits. The Python and CSV pilot exposes a typed operation catalog and scores exact final output. The current runner distinguishes malformed output, unsupported operations, generation limits and incorrect final states. Missing intermediate data blocks the next call. The inventory fixture's frozen replay and the interactive rollout remain distinct evaluations. [Liu et al., §§2–3, arXiv v3](https://arxiv.org/abs/2308.03688v3) · [Workflow protocol](workflow-pilot.md)

**AgentDojo** scores task utility and security properties with explicit checks of agent outputs and environment state. For AgentLineage, run a clean control and a matched synthetic fault case under the same workflow and inspection policy. Use independent deterministic checks for task completion and artifact integrity. A run can complete its required deliverables while leaving an invalid active version elsewhere in the workspace. Publish those outcomes together with valid work lost and actual inspections. This applies the evaluation design to local data-contract faults. [Debenedetti et al., §§3–4, arXiv v3](https://arxiv.org/abs/2406.13352v3)

**τ-bench** evaluates task success against the environment's final state and introduces `pass^k`, the probability that all `k` independent trials of a task succeed, averaged across tasks. If `c` of `n` trials pass, the task contribution is `choose(c, k) / choose(n, k)` for `n >= k`. AgentLineage applies that estimator in a separate study that resets each workflow fixture, varies the decoding seeds and retains every trial outcome. Its first run provides descriptive estimates for the fixed four-task panel. [Yao et al., evaluation scheme and §5.1, arXiv v1](https://arxiv.org/abs/2406.12045v1) · [Repeated-trial protocol](workflow-reliability.md)

AI Control evaluates the joint consequences of oversight for safety and task utility. AgentLineage measures the analogous trade-off using residual synthetic faults, task completion and actual inspection counts. [AI Control](https://arxiv.org/abs/2312.06942)

## Provenance representation

**W3C PROV-DM** supplies the data model for the publication export. An artifact version maps to an `Entity`, a publication step to an `Activity`, and the executing software actor to a `SoftwareAgent`. The publication `used` its exact input versions, the output `wasGeneratedBy` the publication, and the publication `wasAssociatedWith` its actor. The JSON-LD export represents that history using PROV-O. The fault attribution and intervention evidence is stored separately. [W3C PROV-DM, §§2.1, 5.1 and 5.3](https://www.w3.org/TR/prov-dm/) · [W3C PROV-O](https://www.w3.org/TR/prov-o/)

- Record `wasDerivedFrom` when an input contributed to generating the output. A version can be read during an activity and have no influence on a particular output.
- Use `wasRevisionOf` for a derivation that retains substantial content from the preceding entity. An independently published replacement can share the logical artifact key and have its own inputs. Version order alone provides no derivation edge.
- Preserve inspection and withdrawal as separate activities. A validator's result is an observation available only after the inspection result arrives. Quarantine records scope and availability for the affected workflow. PROV invalidation fits the end of the entity's availability in the modeled scope, so a failed content check or a reversible availability change can be represented as its own event. Keep ground-truth origin and outcome labels in a separate evaluator record.

[W3C PROV-DM, §§5.1.8 and 5.2](https://www.w3.org/TR/prov-dm/)

**Provenance in Databases: Why, How, and Where** separates witness sets for the existence of an output (*why*), the structure of its derivation (*how*), and the source locations of copied values (*where*). The existing version graph captures which versions were read. In a future field-level workload, token or cell locations could identify where values were copied from, operation and branch metadata could describe how a result was formed, and stated transformation semantics could support witness queries. These are progressively more specific types of evidence. A version ancestor alone establishes neither a field source nor a repair that would restore task success. [Cheney, Chiticariu, and Tan, §§1.1 and 2–4](https://homepages.inf.ed.ac.uk/jcheney/publications/provdbsurvey.pdf) · [DOI](https://doi.org/10.1561/1900000006)

### A worked controlled repair

In a synthetic inventory merge, two branches each introduce an invalid quantity. The merge reads both versions and is invalid if either branch is invalid. The two versions are injected origins. Each bad branch is sufficient for the invalidity predicate under this transformation, and repairing both is required to make the merged quantity valid if there are no other defects. The provenance graph records the inputs and activity, the evaluator can test individual and joint repairs, and the monitor must rank candidates using only observations available at its decision time. A later reissue built from independent clean inputs may make the final task succeed. The trace would still contain the prior faults and the missed or successful recovery opportunities.

The [literature audit](literature-audit.md) connects these references to the implementation. The [experimental protocol](protocol.md) and [claim register](../CLAIMS.md) document the scope of each result.
