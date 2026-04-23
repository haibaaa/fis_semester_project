# Metric: Pulse Magnitude

## Description
This metric measures the peak victim-side inbound bandwidth during the DNSBOMB concentration phase, expressed in Mbps. It captures the severity of the concentrated burst at the network transport boundary of the target system.

## Theoretical Basis
**Source:** `/papers/dnsbomb_paper.md`, Section: `Practical Experiments / Long-term Experiments`
"Results show that DNSBOMB is quite stable and generates a 2.9Gb/s pulse every 10s, as predicted."

## Measurement Approach
The target-side interface will be observed with packet capture during execution of `dnsbomb.py`, as suggested by `/docs/dnsbomb/setup-and-execution.md` through `tcpdump` monitoring. Post-processing will compute per-interval bandwidth and extract the maximum observed pulse magnitude.

## Expected Outcome
Within the constrained local lab, the target should still experience a sharply elevated ingress burst during the concentration phase, with a magnitude far exceeding the attacker-side send rate. The absolute peak is expected to be lower than large-scale published experiments because the laboratory topology is resource-bounded.

## Operationalisation Risk
Peak bandwidth is highly dependent on capture interval size. If the aggregation window is too coarse, the short burst will be smeared over time and the reported magnitude will be materially understated.
