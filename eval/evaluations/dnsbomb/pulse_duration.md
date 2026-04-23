# Metric: Pulse Duration

## Description
This metric measures the time span of the victim-side concentration burst, expressed in milliseconds. It captures how aggressively the resolver compresses a long accumulation interval into a short response-returning window.

## Theoretical Basis
**Source:** `/papers/dnsbomb_paper.md`, Section: `6.1. Testing Network Bandwidth Occupation`
"the pulsing traffic arrives at the 10s and lasts for about 50ms"

## Measurement Approach
Target-side packet captures will be segmented into high-resolution time bins around the attack round. The pulse duration will be computed as the contiguous interval in which victim-side DNS response bandwidth remains above a defined concentration threshold.

## Expected Outcome
The empirical burst should occupy a brief millisecond-scale window relative to the multi-second accumulation horizon, demonstrating strong time concentration efficiency and validating the paper's description of near-timeout release behaviour.

## Operationalisation Risk
Duration estimates depend on the threshold used to define burst onset and termination. A threshold that is too low will overestimate the pulse window, while one that is too high may fragment a single burst into multiple sub-intervals.
