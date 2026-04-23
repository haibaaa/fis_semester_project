# Metric: Saturation Threshold

## Description
This metric measures the attack query rate at which resolver CPU utilisation first reaches or exceeds 90% of a single core. It operationalises the onset of resolver saturation as a workload threshold rather than as a single fixed attack trace.

## Theoretical Basis
**Source:** `/papers/nsec3_attack_paper.md`, Section: `4.5 Comparison to PoC in CVE-2023-50868`
"We experimentally demonstrate that a query rate in the low hundreds is sufficient to exhaust a single CPU core on unmitigated, open-source resolver implementations"

## Measurement Approach
The attacker script will be executed repeatedly at increasing rates, using the documented `attack.py` interface, while resolver CPU telemetry is sampled for each run. The output will be a QPS-to-peak-CPU table from which the first rate crossing the 90% threshold is selected.

## Expected Outcome
The threshold should emerge in the low-hundreds QPS regime, consistent with the paper's experimental conclusion and the accompanying documentation that emphasises `500+ QPS` as a saturating attack configuration.

## Operationalisation Risk
The threshold is sensitive to host contention, resolver build characteristics, and the granularity of the QPS sweep. A coarse rate schedule can therefore produce an imprecise crossing point unless interpolation or a refined search is applied.
