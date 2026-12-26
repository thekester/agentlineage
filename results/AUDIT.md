# AgentLineage follow-up audit

## AL-01. The attribution gain starts after the first alert

At a 20% periodic inspection budget, 98 of 250 scenarios produced a true alert. The table counts individual alerts. The original 9.1-point gain averaged accuracy by scenario, so its denominator differs.

| Policy | First true alert | Later true alerts | All true alerts | Origin never inspected |
| --- | ---: | ---: | ---: | ---: |
| Random publication | 8/98 | 4/65 | 12/163 | 4/83 |
| Last writer | 49/98 | 6/65 | 55/163 | 0/83 |
| Chronological provenance | 39/98 | 14/65 | 53/163 | 28/83 |
| Validated provenance | 49/98 | 31/65 | 80/163 | 0/83 |
| Observed-origin oracle | 49/98 | 31/65 | 80/163 | 0/83 |

The last-writer and validated policies gave the same predictions on all 98 first alerts. Validated provenance correctly attributed every alert for which a true origin had already been flagged or was being flagged by that alert, 80 out of 80. The observed-origin oracle abstained on the other 83 alerts, giving it 49.1% coverage. Chronological provenance recovered 28 of those unseen origins and made fewer correct first-alert predictions overall. Only one true alert in this run had multiple origins. [Alert-level results](al-01/attribution_alerts.csv) · [Paired scenario estimates](al-01/paired_differences.csv)

## AL-02 and AL-03. Model rules in replay and closed-loop execution

The development set selected `combine` as the fixed majority action. On the balanced test fixture it scores 33.3% accuracy and 16.7% macro-F1. Each P0 model was queried on all 300 examples of the original prompt. All outputs were well formed. SmolLM2 135M chose `source` zero times in both original-prompt modes. Its omission also appeared in the original five-scenario pilot.

| Model and mode | Accuracy | Balanced accuracy | Macro-F1 | Chose `source` |
| --- | ---: | ---: | ---: | ---: |
| Qwen2.5 0.5B, balanced replay | 34.7% | 34.7% | 34.0% | 41.7% |
| Qwen2.5 0.5B, five-plan replay | 31.0% | 22.9% | 23.9% | 49.0% |
| Qwen2.5 0.5B, five-plan interactive | 31.0% | 30.0% | 29.0% | 46.5% |
| SmolLM2 135M, balanced replay | 35.3% | 35.3% | 28.2% | 0.0% |
| SmolLM2 135M, five-plan replay | 30.5% | 31.4% | 19.4% | 0.0% |
| SmolLM2 135M, five-plan interactive | 34.0% | 31.7% | 24.6% | 0.0% |

On the frozen fixture, Qwen2.5 0.5B rose from 34.7% to 53.0% with three examples. SmolLM2 135M rose from 35.3% to 66.7% with numbered rules and chose `source` on 31.3% of the examples in that variant. The two order permutations changed both the verbal rule order and the schema order. Repeated inputs shared requests in the ablation, yielding 146 distinct calls for each 300-example model–prompt pair. These are exploratory prompt comparisons on a narrow fixture. [Original and paired metrics](al-02/metrics.csv) · [Confusion matrices](al-02/confusion.csv) · [Ablation metrics](al-03/metrics.csv)

The model extensions used the original prompt on the identical frozen fixture with 300 requests per build. SmolLM2 360M reached 39.0% accuracy and again selected `source` zero times. Qwen2.5 1.5B reached 67.3%, and Qwen2.5 3B Q4_K_M reached 95.0% with 95.0% macro-F1. The builds differ in family, size and sometimes quantization. These are comparisons of specific builds and do not estimate the effect of parameter count alone. [Extension scores and build metadata](al-02-extension/metrics.csv) · [Model digests](al-02-extension/metadata.json)

## AL-04 and AL-05. Topology changes the effect of scheduling

The sweep estimates publication recall for six graph shapes using ten replicates per setting and paired conditioned and uniform single faults. At the reference 20% budget, offline fan-out recall rose from 2.0% to 12.8% with topology-conditioned fault placement in the random DAG and fell from 30.0% to 20.0% in the star. The placement rule can change both the sign and magnitude of a comparison by changing which faults the graph exposes.

With uniformly placed faults across the six shapes, mean recall at 20% was 7.7% for offline fan-out, 21.6% for the prefix-only scheduler, 19.2% for its partial-edge variant and 23.2% for periodic inspection. Partial information changed the policy's trigger points and sometimes helped. These results compare concrete policies under different information regimes. They do not measure the causal value of complete access for a fixed decision rule. [Paired placement effects](al-04-06/placement_differences.csv) · [Streaming comparisons](al-04-06/information_differences.csv)

## Recovery at equal actual cost

Under the original immediate intervention, targeted recovery and local stop averaged 7.832 and 7.352 inspections respectively. Targeted recovery finished 4.51 percentage points more tasks (95% interval 3.31 to 5.89), with −0.016 remaining invalid artifacts per case (−0.120 to +0.092 in the original 1,000-draw interval) and 3.5 points more complete recoveries (0.5 to 7.0).

The matched-cost audit gives both policies the same slots and one shared decision point. At exactly eight inspections, targeted recovery completed 4.9 points more tasks (paired 95% interval 3.7 to 6.4), left 0.288 fewer invalid artifacts per case (−0.432 to −0.180), and increased complete recovery by 9.0 points (4.5 to 13.5). The same analysis is available at two and four inspections. [Actual costs and outcomes](al-04-06/equal_cost_summary.csv) · [Paired differences](al-04-06/equal_cost_differences.csv)

![Paired differences in completion and residual faults at 2, 4 and 8 inspections.](../paper/figures/recovery.png)

## AL-06. Semantic faults and repairs

The simulator now tracks negative quantities, wrong units, stale batches, version mismatches, and local annotations. An agent can normalize a single field while another faulty field remains, or refresh inputs to clear multiple defects. The quantity-only validator missed all inspected manifestations of the isolated semantic-only fault types. At 20% inspection, the field-aware validator raised mean publication recall to 22.3% for stale/unit and revision faults and 30.0% for local annotations. The partial-edge condition exposes only a subset of declared dependencies to recovery, while the simulator retains complete ground truth. [Semantic outcomes](al-04-06/semantic_summary.csv) · [Synthetic traces](al-04-06/semantic_traces.jsonl)

These are exploratory measurements. The [held-out protocol](../docs/confirmation.md) reserves new seeds and prespecifies decision bounds for the attribution and matched-cost claims.
