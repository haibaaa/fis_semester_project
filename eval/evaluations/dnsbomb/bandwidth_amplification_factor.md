# Metric: Bandwidth Amplification Factor

## Description
This metric measures the ratio between victim-side output bandwidth and attacker-side input bandwidth during a DNSBOMB pulse, expressed as output Mbps divided by input Kbps. It captures the end-to-end amplification achieved by combining packet-number, size, and time concentration effects in the DNS resolution path.

## Theoretical Basis
**Source:** `/papers/dnsbomb_paper.md`, Section: `4.4 / Practical Experiments`
"the practical BAF listed in Table 2 is less than the theoretical BCE shown in Table 1. As analyzed in Section 4.4, BAF (BCE) is equal to PCE * SCE * TCE."

## Measurement Approach
The attack described in `/docs/dnsbomb/setup-and-execution.md` will be launched from `dnsbomb.py`, while simultaneous bandwidth measurements are taken for the attacker and the target. The output will store attacker-side and victim-side bandwidth traces and compute the derived amplification factor for the pulse event.

## Expected Outcome
The empirical BAF should be several orders of magnitude larger than unity and materially validate the paper's claim that DNSBOMB converts low-rate adversarial traffic into high-rate victim-side bursts. The practical value is expected to remain below the theoretical bound because implementation constraints reduce concentration efficiency.

## Operationalisation Risk
Bandwidth calculations are sensitive to sampling interval, packet-capture loss, and whether the measurement window is aligned with the pulse concentration phase. Misalignment can substantially understate the realised amplification factor.
