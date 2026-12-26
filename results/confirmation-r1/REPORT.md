# Reserved-seed confirmation

The [fixed protocol](../../docs/confirmation.md) reserves seeds 503, 547, 593, 641 and 691. The restricted runs generate only the 20% attribution comparison and the targeted-versus-local comparison at eight realized inspections. An initial command sequence that included auxiliary outputs was interrupted and isolated before analysis. The results here use a fresh, restricted rerun. The tests, directions and thresholds stayed fixed.

| Prespecified treatment minus baseline | Matched scenarios | Estimate and ordinary 95% interval | Adjusted one-sided bound | Decision |
| --- | ---: | ---: | ---: | --- |
| Chronological minus validated, true alerts with no observed origin | 53 | +32.36 pp [+20.85, +44.15] | lower +20.09 pp | Above zero |
| Targeted minus local, task completion | 250 | +6.64 pp [+5.04, +8.35] | lower +4.92 pp | Above zero |
| Targeted minus local, remaining invalid artifacts per case | 250 | −0.412 [−0.604, −0.240] | upper −0.228 | Below the +0.10 margin |

All three endpoints pass the predeclared one-sided bounds using 10,000 paired, family-stratified bootstrap draws and a Bonferroni tail probability of 0.05/3. Validated attribution is structurally zero when no true origin has been flagged, so the first estimate measures chronological recovery among eligible cases. The recovery endpoints apply to the shared delayed intervention on held-out draws of the same synthetic generator.

The attribution runner generated 250 cases and 1,250 measurements in **15.118 s**. Recovery produced 500 rows in **0.268 s**, with eight inspections in every row. The prespecified evaluator ran in **0.890 s**. All three commands exited successfully. [Exact bound decisions](decisions.json) · [Attribution command](timings/confirm-attribution.json) · [Recovery command](timings/confirm-recovery.json) · [Evaluator command](timings/confirm-evaluate.json)
