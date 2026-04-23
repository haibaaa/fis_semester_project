# Theory to Simulation Link: NSEC Zone Walking

## Variable Mapping
The theoretical mechanics described in `/papers/zone_walking.md` are directly implemented in the `malicious-ns/sign_zone.sh` script:
- **Zone Origin:** The `ZONE_NAME="attack.er"` variable sets the target namespace.
- **NSEC Records:** By using the standard `dnssec-signzone` command without the `-3` (NSEC3) flag, the script forces the creation of plaintext NSEC records.
- **Linked List Construction:** The `attack.er.zone` file includes multiple sensitive labels (`admin`, `api`, `vpn`). The signing process automatically generates the canonical ordering (e.g., `admin` -> `api` -> `vpn`) that `ldns-zwalk` exploits.

## Scaling Argument
The lab demonstrates a rapid enumeration of 7-10 subdomains in milliseconds. In a real-world scenario, such as a Top-Level Domain (TLD) or a large enterprise zone (e.g., `company.com`), this scales linearly. An attacker can map tens of thousands of subdomains, revealing development environments, internal database clusters, and IPv6 endpoints. As `/papers/zone_walking.md` notes, NSEC act as a "treasure map" for IPv6, where traditional brute-force scanning is mathematically impossible due to the massive address space.

## Parameter Choice: Why Plaintext NSEC?
The choice to sign with plaintext NSEC (instead of NSEC3) is a deliberate methodological decision to establish the **Baseline of Information Leakage**. 
- It validates the paper's claim that NSEC is a protocol-compliant alternative to a Zone Transfer (AXFR).
- It provides the necessary contrast for the NSEC3-Encloser attack, proving that the solution to this privacy leak (hashing) introduced a new performance vulnerability.
