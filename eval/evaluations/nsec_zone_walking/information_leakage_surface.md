# Metric: Information Leakage Surface

## Description
This metric measures the number of security-relevant labels disclosed by the NSEC walk, with emphasis on sensitive names such as `admin`, `api`, and `vpn`. The metric captures the reconnaissance surface exposed by plaintext NSEC records at the DNS naming layer.

## Theoretical Basis
**Source:** `/papers/zone_walking.md`, Section: `## 3. Threat Landscape: Why Zone Enumeration Matters`
"NSEC records act as a 'treasure map,' revealing the exact addresses of active IPv6 hosts."

## Measurement Approach
Recovered labels from `ldns-zwalk` will be filtered against a predefined sensitivity vocabulary derived from the lab zone and supporting documentation. The output will report both the total recovered label count and the subset cardinality corresponding to sensitive operational labels.

## Expected Outcome
The walk should facilitate unauthorised zone content disclosure for all sensitive labels embedded in the laboratory namespace, demonstrating that the security concern is not merely aggregate enumeration but targeted disclosure of operationally valuable names.

## Operationalisation Risk
Sensitivity is context-dependent: a label can be strategically important even if it does not match the predefined vocabulary. Accordingly, the metric captures a lower bound on leakage salience rather than the full semantic risk of disclosed naming information.
