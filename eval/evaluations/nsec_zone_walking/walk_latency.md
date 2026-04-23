# Metric: Walk Latency

## Description
This metric measures total wall-clock time required to exhaust the NSEC chain of the signed laboratory zone. It captures the temporal complexity of zone enumeration at the DNS application layer by observing the end-to-end runtime of the automated traversal process.

## Theoretical Basis
**Source:** `/papers/zone_walking.md`, Section: `## 3. Threat Landscape: Why Zone Enumeration Matters`
"Tools like `ldns-zwalk` can automate the traversal of the NSEC chain, mapping thousands of subdomains in seconds."

## Measurement Approach
The attacker container will execute `ldns-zwalk` against `malicious-ns`, and collection code will wrap the command with high-resolution wall-clock timing. The output will be a single-row structured record containing start time, end time, elapsed seconds, and recovered label count.

## Expected Outcome
The operation should exhibit low temporal complexity for the laboratory zone and complete within a short interval consistent with the paper's claim that automated NSEC traversal can map large namespaces in seconds. The latency should scale with the number of disclosed labels rather than with blind-search uncertainty.

## Operationalisation Risk
Latency may be influenced by Docker scheduling, DNS retransmissions, or tool initialization overhead that is proportionally large in a small zone. Consequently, the measurement is best interpreted as end-to-end operational latency rather than a pure protocol-processing constant.
