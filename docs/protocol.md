# Experimental protocol

## Workload and observations

Each scenario schedules 40 publications across four roles. The graph links each publication to exact input versions. Version numbers describe publication history, and a revision only depends on the versions it explicitly reads. A clean revision can become active while an earlier version stays quarantined.

The five equally sized families cover nominal runs, isolated faults, propagated faults, independent faults from two agents, and a fault followed by a clean revision. Faults are negative quantity values. A deterministic agent carries any negative input forward and combines nonnegative inputs into a nonnegative quantity. The origin of a new fault is the publication where the experiment injected it. A descendant can inherit several origins. The generator selects fault positions conditional on topology to obtain the desired families, which influences comparisons involving the graph.

The monitor receives the scheduled dependency graph and the results of inspections. The scheduler uses graph structure and the budget, with no payload access. Each inspection reads one payload. The evaluation harness joins results with origin labels after the policies run. The reference validator perfectly observes a quantity's sign. A sensitivity run gives it a 2% false-positive probability and a 10% false-negative probability per inspected publication. Each scenario and publication uses the same fixed validator draw across policies.

## A. Origin attribution

All four methods see the same periodically inspected events at 20% and 100% budgets. Random selects one publication available at the time of the alert. Last writer returns the alerted publication. Chronological chooses its earliest upstream version. Validated provenance traces upstream, stops at inspected clean branches and picks the earliest ancestor already flagged. It falls back to the alerted version when it finds no such ancestor.

An attribution is correct when the predicted version matches any recorded origin of the alerted version. Attribution accuracy conditions on true alerts. Attribution precision includes false alerts in the denominator. The monitor processes observations in publication order and uses only the validated results available at each step.

## B. Recovery

All policies start from the same 20% periodic slots and two-publication validation latency. Slots on suppressed work cost no inspection. The reference policy observes without intervening. A global stop withdraws the alerted version and prevents all new publications. A local stop also withdraws the alerted version and stops future publications by its author. Targeted recovery withdraws the alerted version and its already-published descendants from the available history. Work whose exact input version becomes unavailable is skipped. When a head version is withdrawn, the latest still-available version becomes active.

Task completion is the fraction of planned deliverable keys with a valid active version at the end. Remaining invalid artifacts counts invalid active versions. Valid work lost counts valid publications withdrawn or skipped. The false quarantine rate counts withdrawn valid publications over all valid publications in the uninterrupted trace. Recovery success is the share of faulty scenarios that finish with zero invalid active versions. Natural correction also counts as success, so the no-intervention policy provides a reference.

## C. Inspection under a budget

The budgets are 5%, 10%, 20%, 50%, and 100%, rounded up to a whole inspection. Random chooses slots without replacement. Periodic spaces slots with a seeded phase. Graph priority ranks events by the number of transitive downstream publications in the declared plan, with seeded tie breaking. This assumes the plan is known before publication and charges only for payload inspections.

Publication recall is the number of true alerts divided by all invalid publications in the uninterrupted trace. Origin recall is the fraction of distinct injected origins represented in at least one true alert. Detection delay measures publications elapsed from each detected origin to its first alert. Undetected origins contribute to origin recall and have no delay estimate. Alert precision, F1, false alert rate and inspection counts are also recorded.

## D. Ollama pilot

The model chooses `source`, `combine`, or `flag` for each publication. The simulator supplies the role and observed parent quantities, executes the chosen operation, then applies planned injections at their scheduled steps. A well-formed rule mistake can introduce or mask an invalid value. A malformed response uses the expected operation and is counted as a format error. The evaluator records newly introduced origins and preserves the original injections in a separate field. The model trials report conditional rule agreement and downstream behavior on the pilot traces.

## Analysis

Each reported mean gives equal weight to scenarios where the metric is defined. The 95% intervals use 1,000 percentile bootstrap draws stratified by scenario family. Paired comparisons subtract the two policies' scores within each scenario before resampling. Empty cells indicate an undefined metric. These intervals describe variation under the synthetic generator. The five-scenario model runs are descriptive pilots.
