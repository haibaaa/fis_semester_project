# Metric: Attacker Bandwidth Cost

## Description
This metric measures the average bandwidth consumed by the attacker while constructing a DNSBOMB pulse, expressed in Kb/s. It operationalises the attacker's resource expenditure and therefore the economic asymmetry of the attack.

## Theoretical Basis
**Source:** `/papers/dnsbomb_paper.md`, Section: `Practical Attacks`
"The average attacker-side bandwidth is only 426.4Kb/s, while the victim-side bandwidth is in the hundreds of Mb/s"

## Measurement Approach
During execution of `dnsbomb.py`, attacker egress traffic will be sampled over the full accumulation interval. The collector will emit a time series and an average Kb/s summary so that attacker cost can be compared directly with victim-side pulse magnitude and BAF.

## Expected Outcome
The attacker-side bandwidth should remain modest relative to the victim-side burst, confirming that DNSBOMB is not dependent on volumetric source bandwidth in the conventional flooding sense. In the local lab, the value should remain in a low-rate regime even if it does not numerically match Internet-scale experiments.

## Operationalisation Risk
Average attacker bandwidth can be underestimated if spoofed packets are sampled after rate shaping or overestimated if startup and teardown traffic are included. The observation window therefore needs explicit alignment with the intentional accumulation phase.
