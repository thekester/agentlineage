# AgentLineage scientific revision

## Immutable v0.1.0 replication

The baseline runner extracted commit `d7f4d65209ddf0943db76c887951a218cfb714de` from local Git into a temporary directory. The archived source passed 7 tests on Python 3.11.9. The reference and noisy-validator runs each generated 250 scenarios and 6,750 measurements. All six regenerated files in each run matched their archived counterparts byte for byte. The original published data directories also match the Git object. [Reproduction commands, timings and file digests](baseline_reproduction.json)

## Attribution and availability

The validated policy searches for an earlier flagged ancestor and otherwise uses the alerted publication. At the first emitted alert, earlier inspections can be clean, but there are no earlier positive results. The only possible prediction is the alerted version, which is exactly the last-writer rule. The emitted-alert table confirms identical predictions case by case under both validators and both budgets.

| Validator and budget | Emitted alerts | First alert, validated and last writer | Later alerts, validated | Later alerts, last writer | Validated hits among observed origins | Oracle coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Perfect, 20% | 163 | 49/98 | 31/65 | 6/65 | 80/80 | 80/163 |
| Perfect, 100% | 782 | 200/200 | 582/582 | 50/582 | 782/782 | 782/782 |
| Noisy, 20% | 185 | 42/117 | 25/68 | 8/68 | 67/69 | 69/185 |
| Noisy, 100% | 892 | 131/223 | 475/669 | 94/669 | 606/675 | 675/892 |

At 20% with the perfect validator, 25 of 163 true alerts had an origin flagged strictly beforehand. The other observed origins were available at the current decision. Validated provenance matched the restricted oracle on both perfect-validator runs. At 20%, chronological provenance also identified 28 of 83 origins that remained unflagged. A deterministic two-origin counterexample demonstrates that the equality is empirical: an earlier flagged intermediary with a still-unflagged root can outrank a second, visible true origin at a merge. [Perfect-validator alerts](attribution/attribution_alerts.csv) · [Noisy-validator alerts](attribution-noisy/attribution_alerts.csv) · [Paired scenario estimates](attribution/paired_differences.csv) · [Attribution figure (PDF)](figures/attribution.pdf)

## Fixed-input replay and the `source` diagnostic

Both local models received the same 300 frozen replay examples, 100 per action, with the original prompt. The input fixture matches the prior AL-02 fixture byte for byte. Each model made 300 balanced replay requests, 80 additional requests for the paired five-plan replay, and 200 requests in interactive execution. Paired replay scored 200 examples per model and reused compatible original-prompt requests. Ollama reported zero VRAM for both runs. The Python rule was included as a fixture check and the development-set majority as a classification baseline.

| Executor, original balanced replay | Balanced accuracy | Macro-F1 | Correct `source` decisions on empty inputs | Format errors |
| --- | ---: | ---: | ---: | ---: |
| Development majority | 33.3% | 16.7% | 0/100 | 0/300 |
| Python rule | 100% | 100% | 100/100 | 0/300 |
| Qwen2.5 0.5B Instruct | 33.0% | 31.4% | 50/100 | 0/300 |
| SmolLM2 135M | 35.0% | 27.9% | 0/100 | 0/300 |

SmolLM2 chose `source` zero times in both original-prompt CPU modes, so the closed-loop feedback is unnecessary to reproduce the symptom. In the fixed-input probe, the original prompt, line breaks alone, enum reversal alone and neutral labels each produced 0/100 correct empty-input decisions. Reversing the rule text alone restored 26/100 and numbering the rules restored 77/100. Balanced accuracy with numbering was 66.3%. These interventions isolate sensitivity to rule presentation and order in this fixture. They leave the model's internal mechanism open. The six variants each made 146 distinct requests for 300 fixture cases. The 100 empty-input examples cover four distinct role prompts, so responses within a role are dependent. [Confusion matrices](replay/confusion.csv) · [Class distributions](replay/class_distribution.csv) · [Role scores](replay/role_accuracy.csv) · [Probe decisions](source-probe/decisions.jsonl) · [Source diagnostic figure (PDF)](figures/smollm2_source_probe.pdf)

## Topology and strictly causal scheduling

The topology audit ran six shapes, ten one-factor settings, ten seed replicates per shape/setting and two paired placements, for 1,200 synthetic case placements. It recorded 18,000 topology policy measurements at five budgets and 2,400 measurements in the separate reference-setting information sweep. The scope includes the five requested graph shapes and the modular DAG extension. The latency sweep holds placement, graph, and inspection schedule fixed at each seed, shape and event count.

At 20% inspection on the reference settings with uniform placement, mean publication recall was 7.7% for offline fan-out, 21.6% for the prefix-only scheduler, 19.2% with masked edges, and 23.2% for periodic inspection. At matched budget, conditioning raised offline fan-out recall in the random DAG from 2.0% to 12.8% and lowered it in the star from 30.0% to 20.0%. The policies differ in both available information and scoring rule. The streaming regression verifies that a policy sees only the current notice and that the evaluator reads the selected payload before advancing the stream. Additional tests reject extra or missing publications relative to the declared horizon. [Topology estimates](sensitivity/topology_summary.csv) · [Paired information contrasts](sensitivity/information_differences.csv) · [Topology figure (PDF)](figures/topology_at_matched_budget.pdf)

## Recovery at actual cost

The immediate comparison used 250 paired cases and 200 faulty cases for the complete-recovery rate. The equal-cost comparison repeats those cases at two, four and eight inspections with a shared decision delay.

| Outcome | Local, immediate | Targeted, immediate | Targeted minus local, immediate (95% interval) | Local, eight | Targeted, eight | Targeted minus local, eight (95% interval) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Actual inspections per case | 7.352 | 7.832 | +0.480 [+0.368, +0.616] | 8 | 8 | 0 [0, 0] |
| Valid publications lost per case | 2.224 | 0 | −2.224 [−2.716, −1.788] | 2.160 | 0 | −2.160 [−2.608, −1.772] |
| Remaining invalid artifacts per case | 1.484 | 1.468 | −0.016 [−0.116, +0.092] | 1.656 | 1.368 | −0.288 [−0.432, −0.180] |
| Task completion | 88.69% | 93.20% | +4.51 pp [+3.31, +5.88] | 88.23% | 93.12% | +4.89 pp [+3.72, +6.39] |
| Complete recovery | 30.0% | 33.5% | +3.5 pp [+0.5, +7.0] | 25.5% | 34.5% | +9.0 pp [+4.5, +13.5] |

Zero valid publications lost under targeted recovery is conditional on the perfect sign validator and deterministic propagation in these runs. The delayed and partial-observability regressions show how already published dependents can survive a hidden relation, and how an independent revision survives a delayed alert on its older version. [Case rows](sensitivity/equal_cost.csv) · [All paired intervals](sensitivity/equal_cost_differences.csv) · [Recovery figure (PDF)](figures/targeted_minus_local.pdf)

## Commands, execution coverage and runtime

Run the reproduction from the repository root with fresh output paths. The local model phases require the named Ollama builds already on disk. Figures use installed Matplotlib. The runner records exact child commands and exit status; the table gives wall time for the measured run. Several tasks overlapped on the same laptop, so these timings characterize this run rather than a speed benchmark.

```powershell
python scripts/reproduce_baseline.py --output results/scientific-revision/baseline_reproduction.json
python scripts/run_scientific_revision.py --phase replay source-probe
python scripts/run_scientific_revision.py --phase attribution attribution-noisy
python scripts/run_scientific_revision.py --phase tests sensitivity figures
python scripts/run_scientific_revision.py --phase confirm-attribution confirm-recovery confirm-evaluate --output results/confirmation-r1
```

| Measured stage | Actual coverage | Wall time |
| --- | --- | ---: |
| Archived v0.1.0 tests | 7 passed | 0.787 s |
| Archived reference / noisy runs | 250 cases, 6,750 measurements and six byte-equal files each | 5.800 s / 6.100 s |
| Revised perfect / noisy attribution and pilot policies | 250 cases and 7,250 measurements each | 16.101 s / 16.153 s |
| CPU model replay and interactive | 1,160 actual local requests across both models | 188.142 s |
| CPU SmolLM2 probe | 876 actual local requests; 1,800 scored fixtures | 100.924 s |
| Topology, visibility, recovery and semantic audit | 18,000 topology, 2,400 information, 4,800 topology-recovery, 4,000 baseline-recovery and 400 semantic rows | 6.927 s |
| Revised tests | 26 passed | 2.464 s |
| Figures | Four vector PDFs and four 300 dpi PNGs | 2.485 s |

All stages exited successfully. The archived benchmark used no remote services. The revision used local integration with Ollama only for model scoring, and neither the policies nor model responses could execute host commands. The [limitations](../../docs/limitations.md) and [claim register](../../CLAIMS.md) describe the scope of inference. The [reserved-seed results](../confirmation-r1/REPORT.md) have separate data and timings.
