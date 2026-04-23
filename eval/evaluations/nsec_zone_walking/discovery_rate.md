# Metric: Discovery Rate

## Description
This metric measures the rate at which valid zone labels are disclosed during automated NSEC traversal, expressed as recovered records per second. The observation is situated at the DNS application layer, because the leakage arises from authenticated denial-of-existence responses that reveal adjacent labels in the signed namespace.

## Theoretical Basis
**Source:** `/papers/zone_walking.md`, Section: `## 3. Threat Landscape: Why Zone Enumeration Matters`
"Tools like `ldns-zwalk` can automate the traversal of the NSEC chain, mapping thousands of subdomains in seconds."

## Measurement Approach
Collection will invoke `docker compose exec attacker ldns-zwalk @malicious-ns attack.er` as documented in `/docs/nsec-walking/setup-and-execution.md`. The command stdout will be timestamped and parsed into a line-delimited record stream so that total recovered labels can be divided by wall-clock execution time to yield records/sec.

## Expected Outcome
The empirical results should exhibit a high disclosure throughput consistent with automated traversal of the canonical NSEC chain. In the constrained lab zone, the rate should still demonstrate that enumeration is operationally efficient rather than brute-force bounded.

## Operationalisation Risk
The measured rate may be distorted by container startup lag, stdout buffering in `ldns-zwalk`, or the small cardinality of the laboratory zone, which may inflate the apparent records/sec relative to larger production zones.
