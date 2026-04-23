# Metric: Hash Computation Cost

## Description
This metric measures the marginal time spent by the resolver performing NSEC3-related hash computations per adversarial query, expressed in microseconds. It targets the computational asymmetry at the cryptographic-processing layer that makes the attack economically favourable to the adversary.

## Theoretical Basis
**Source:** `/papers/nsec3_attack_paper.md`, Section: `4.4`
"The latter is dependent on the number of iterations, multiplied by the number of enclosed labels in the request (up to 125), roughly multiplied again by the hash operations incurred by hashing the digest plus salt"

## Measurement Approach
The collection process will run attack traffic with fixed rate and duration while measuring resolver-side processing time attributable to NSEC3 validation. The resulting per-query overhead will be estimated by comparing adversarial-query handling against a benign-query baseline under identical container conditions.

## Expected Outcome
Per-query computation time should rise materially above the benign baseline, reflecting the iteration count, label depth, and salt-dependent SHA-1 workload described in the paper. The metric should therefore expose the protocol-level parametric rationale behind resolver exhaustion.

## Operationalisation Risk
Directly isolating hash cost from total recursive-validation cost is difficult. The estimate may therefore absorb unrelated components such as signature validation, cache misses, and scheduler overhead, making it an upper-bound proxy rather than a perfectly decomposed timing primitive.
