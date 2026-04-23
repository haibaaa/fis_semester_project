# Metric: Enumeration Completeness

## Description
This metric measures the percentage of zone labels recovered by the NSEC walk relative to the ground-truth signed zone contents. It operationalises the completeness of DNS namespace disclosure at the protocol layer by comparing enumerated labels to the authoritative zone definition.

## Theoretical Basis
**Source:** `/papers/zone_walking.md`, Section: `## 3. Threat Landscape: Why Zone Enumeration Matters`
"Admins frequently disable Zone Transfers (AXFR) to prevent mapping, but NSEC provides a protocol-compliant alternative for attackers."

## Measurement Approach
`ldns-zwalk` output from `docker compose exec attacker ldns-zwalk @malicious-ns attack.er` will be normalised into a recovered-label set and compared against the signed zone labels documented in the lab corpus. The result will be emitted as a percentage value together with the recovered and expected label counts.

## Expected Outcome
The expected outcome is near-total recovery of the signed labels, because the paper frames NSEC traversal as a protocol-compliant substitute for disabled AXFR-based disclosure. Any shortfall should be attributable to collection artefacts rather than to a privacy-preserving property of NSEC itself.

## Operationalisation Risk
Ground-truth extraction can be confounded by apex records, DNSSEC auxiliary records, or formatting differences between `ldns-zwalk` output and zone-file labels. A small lab zone also limits the statistical richness of the completeness estimate.
