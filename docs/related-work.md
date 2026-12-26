# Related work

Yu and Cui define the origin as the agent and program version that introduced observed behavior into a code lineage. AgentLineage uses the same level of version specificity for a controlled inventory simulation. The present experiments assume explicit version dependencies and track injected fault origins. [Origin Attribution for Unsafe Behavior in Self-Evolving Multi-Agent Coding Systems](https://arxiv.org/abs/2610.17488)

Who&When annotates responsible agents and decisive steps in observed task failures. It provides a point of comparison for the attribution target. The benchmark here uses synthetic version labels and varies which origins an inspection can reveal. [Which Agent Causes Task Failures and When?](https://arxiv.org/abs/2505.00212)

MAST describes failure modes in specification and design, inter-agent coordination, and verification and termination. Those categories motivate broadening the workload beyond a single sign check. The new semantic cases focus on verification and data consistency. [Why Do Multi-Agent LLM Systems Fail?](https://arxiv.org/abs/2503.13657)

CASPIAN studies detection and attribution in streams of multi-agent events. The offline, online and partial comparison in AgentLineage isolates a simpler design choice about when dependency information becomes available. [CASPIAN](https://arxiv.org/abs/2605.19240)

AI Control evaluates the joint consequences of oversight for safety and task utility. AgentLineage measures the analogous trade-off using residual synthetic faults, task completion and actual inspection counts. [AI Control](https://arxiv.org/abs/2312.06942)
