# Metric: Accumulation Efficiency

## Description
This metric measures the ratio of pending client queries accumulated by the resolver to the number of upstream queries emitted toward the authoritative side during the same attack round. It operationalises the packet-number concentration mechanism that DNSBOMB exploits through query aggregation.

## Theoretical Basis
**Source:** `/papers/dnsbomb_paper.md`, Section: `Analysis of DNS Query Aggregation Mechanism`
"the DNS query aggregation mechanism aggregates identical queries received within a short time window into one single outgoing query"

## Measurement Approach
During a controlled DNSBOMB round, the collector will count attacker-originated spoofed queries accepted into the pending set and compare them to reflector-to-upstream query transmissions captured on the resolver side. The output will report the derived packet number concentration efficiency as a ratio and as its constituent counts.

## Expected Outcome
The observed ratio should be substantially greater than one, because the exploited resolver is expected to aggregate many equivalent client queries into a much smaller number of upstream requests. This is the mechanism that makes large pulse construction possible despite modest adversary bandwidth.

## Operationalisation Risk
Pending-query cardinality may be difficult to observe directly without resolver instrumentation, and packet capture can miss transient retransmissions or internal retries. Consequently, the metric may require inference from correlated traces rather than direct counter exposure.
