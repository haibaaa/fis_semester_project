# Metric: Legitimate Query Loss

## Description
This metric measures the percentage of benign resolver queries that fail, time out, or are dropped during the NSEC3-encloser attack. It operationalises service degradation at the client-visible resolution layer rather than merely internal CPU stress.

## Theoretical Basis
**Source:** `/papers/nsec3_attack_paper.md`, Section: `Abstract`
"at a rate of 150 malicious NSEC3 records per second, depending on the DNS implementation, the loss rate of benign DNS requests varies between 2.7% and 30%."

## Measurement Approach
During the adversarial workload, a concurrent benign-query stream will probe the victim resolver using uncached lookups. The resulting successes and failures will be logged and aggregated into a percentage loss metric, with secondary validation from resolver-side logs where available.

## Expected Outcome
The empirical results should demonstrate non-zero benign-query loss during sustained attack traffic, with the loss rate rising materially once resolver CPU utilisation enters the saturation regime. Exact values may diverge from the paper because the laboratory implementation focuses on a single resolver stack.

## Operationalisation Risk
Loss can be overstated by client timeout selection, network jitter, or cache effects, and understated if retry behaviour masks failures. The metric therefore depends critically on deterministic timeout parameters and explicit separation of retries from primary query outcomes.
