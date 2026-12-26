# Experimental protocol

The v0.1.0 baseline is Git object `d7f4d65209ddf0943db76c887951a218cfb714de`. The archived source and artifacts are used as the reproduction target. This version of the protocol describes the revised measurements and retains the original policy definitions.

## Workload and observations

Each scenario schedules 40 publications across four roles. The graph links each publication to exact input versions. Version numbers describe publication history, and a revision only depends on the versions it explicitly reads. A clean revision can become active while an earlier version stays quarantined.

The five equally sized families cover nominal runs, isolated faults, propagated faults, independent faults from two agents, and a fault followed by a clean revision. Faults are negative quantity values. A deterministic agent carries any negative input forward and combines nonnegative inputs into a nonnegative quantity. The origin of a new fault is the publication where the experiment injected it. A descendant can inherit several origins. The generator selects fault positions conditional on topology to obtain the desired families, which influences comparisons involving the graph.

The monitor receives the scheduled dependency graph and the results of inspections. The scheduler uses graph structure and the budget, with no payload access. Each inspection reads one payload. The evaluation harness joins results with origin labels after the policies run. The reference validator perfectly observes a quantity's sign. A sensitivity run gives it a 2% false-positive probability and a 10% false-negative probability per inspected publication. Each scenario and publication uses the same fixed validator draw across policies.

## A. Origin attribution

All four methods see the same periodically inspected events at 20% and 100% budgets. Random selects one publication available at the time of the alert. Last writer returns the alerted publication. Chronological chooses its earliest upstream version. Validated provenance traces upstream, stops at inspected clean branches and picks the earliest ancestor already flagged. It falls back to the alerted version when it finds no such ancestor.

An attribution is correct when the predicted version matches any recorded origin of the alerted version. Attribution accuracy conditions on true alerts. Attribution precision includes false alerts in the denominator. The monitor processes observations in publication order and uses only the validated results available at each step.

| Revision metric | Denominator and event time |
| --- | --- |
| `first_alert_accuracy` | The first emitted alert in a scenario, counting a false alert as incorrect. The metric is undefined when no alert is emitted. |
| `subsequent_alert_accuracy` | All later emitted alerts, counting false alerts as incorrect. |
| `prior_origin_observed_rate` | True alerts with an origin already flagged strictly before the current alert, divided by true alerts. |
| `attribution_given_observed_origin` | True alerts with an origin flagged earlier or by the current alert. |
| `attribution_given_unobserved_origin` | True alerts with no origin flagged by the time of attribution. Later inspections cannot change this stratum. |
| `attribution_coverage` | Alerts receiving an attribution divided by all emitted alerts. |

An observed-origin oracle uses the labels after policy execution. It attributes an alert to a true origin only when that origin has been flagged by the decision and otherwise abstains. Its observed-origin ceiling is defined for policies restricted to already flagged versions. The alert table records the number of origins and whether an origin is ever inspected to distinguish visibility from budget coverage. Missing inspections leave a topology path open. An observed clean result prunes that path for validated attribution.

## B. Recovery

All policies start from the same 20% periodic slots and two-publication validation latency. Slots on suppressed work cost no inspection. The reference policy observes without intervening. A global stop withdraws the alerted version and prevents all new publications. A local stop also withdraws the alerted version and stops future publications by its author. Targeted recovery withdraws the alerted version and its already-published descendants from the available history. Work whose exact input version becomes unavailable is skipped. When a head version is withdrawn, the latest still-available version becomes active.

Task completion is the fraction of planned deliverable keys with a valid active version at the end. Remaining invalid artifacts counts invalid active versions. Valid work lost counts valid publications withdrawn or skipped. The false quarantine rate counts withdrawn valid publications over all valid publications in the uninterrupted trace. Recovery success is the share of faulty scenarios that finish with zero invalid active versions. Natural correction also counts as success, so the no-intervention policy provides a reference.

The paired targeted-minus-local comparison reports all five outcomes together, including actual inspections. Immediate policies can spend different amounts because some later publications are skipped. The matched-cost design selects two, four or eight periodic slots in the first half, then applies all resulting alerts at a shared decision point after the last first-half validation. This keeps cost and timing equal within each pair. The reserved-seed experiment runs just the eight-inspection targeted/local comparison.

## C. Inspection under a budget

The budgets are 5%, 10%, 20%, 50%, and 100%, rounded up to a whole inspection. Random chooses slots without replacement. Periodic spaces slots with a seeded phase. Graph priority ranks events by the number of transitive downstream publications in the declared plan, with seeded tie breaking. This assumes the plan is known before publication and charges only for payload inspections.

Publication recall is the number of true alerts divided by all invalid publications in the uninterrupted trace. Origin recall is the fraction of distinct injected origins represented in at least one true alert. Detection delay measures publications elapsed from each detected origin to its first alert. Undetected origins contribute to origin recall and have no delay estimate. Alert precision, F1, false alert rate and inspection counts are also recorded.

The controlled sensitivity grid includes chain, star, tree, diamond, random DAG and an exploratory modular DAG. A pair shares the graph and a random draw for placement. Uniform placement draws from all publications. Conditioned placement draws from publications with at least two transitive descendants. The four-agent, 40-publication, two-step-delay reference setting is the center of the one-factor sweep. Schedules are held fixed across latency and role-count variants at the same topology, seed and event count.

The streaming evaluator delivers a frozen notice containing only the current step and already exposed parent IDs. The online scheduler knows the number of publications and spends one slot per quota window. The evaluator reads the current payload only after selection and joins fault labels after the stream ends. A partial variant drops each parent edge with probability 0.5. The offline fan-out scorer can see the full future graph. Both are compared with the same inspection counts and the periodic control.

## D. Ollama pilot

The model chooses `source`, `combine`, or `flag` for each publication. The simulator supplies the role and observed parent quantities, executes the chosen operation, then applies planned injections at their scheduled steps. A well-formed rule mistake can introduce or mask an invalid value. A malformed response uses the expected operation and is counted as a format error. The evaluator records newly introduced origins and preserves the original injections in a separate field. The model trials report conditional rule agreement and downstream behavior on the pilot traces.

Replay loads the same frozen JSONL records for every executor. Python produces the parent quantities once and a replay response has no effect on a later fixture. The balanced set contains 100 cases per action. Metrics include balanced accuracy, macro-F1, class supports and confusion matrices. Per-role accuracy is the fraction of cases answered correctly in that role. The per-role balanced accuracy and macro-F1 average over the classes present in the role. The paired five-plan replay and interactive runs share the plans, while the latter is allowed to change later inputs through its typed actions. The client uses loopback HTTP with proxies and redirects disabled. The revision records CPU generation options, loaded VRAM, fixture digest and actual request counts.

## Analysis

Each reported mean gives equal weight to scenarios where the metric is defined. The 95% intervals use 1,000 percentile bootstrap draws stratified by scenario family. Paired comparisons subtract the two policies' scores within each scenario before resampling. Empty cells indicate an undefined metric. These intervals describe variation under the synthetic generator. The five-scenario model runs are descriptive pilots.

The topology and matched-cost exploratory summaries use 500 draws. The [scientific revision](../results/scientific-revision/REPORT.md) also reports pooled alert counts and their different unit of analysis. The [confirmation protocol](confirmation.md) reserves separate seeds, endpoints, margins and adjusted bounds; its artifacts live in a distinct directory.
