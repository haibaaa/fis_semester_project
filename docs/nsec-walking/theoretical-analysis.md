# NSEC Zone Walking: Theoretical Analysis

## Source Linkage

The theoretical foundation for the NSEC Zone Walking vulnerability is derived directly from `/papers/zone_walking.md`. The document outlines how the initial cryptographic design of DNSSEC inadvertently created a severe information leakage surface.

## Protocol Analysis

The vulnerability is rooted in the "Denial of Existence" mechanism defined in RFC 4033:

1. **The NSEC Record**: When a recursive resolver queries an authoritative nameserver for a non-existent domain (NXDOMAIN), DNSSEC requires the nameserver to provide cryptographic proof that the domain truly does not exist. 
2. **Lexicographical Ordering**: To accomplish this without signing records dynamically on-the-fly (which is computationally prohibitive), administrators pre-sign the zone. The zone's subdomains are sorted alphabetically (lexicographically), and NSEC records are created that point from one existing domain to the *next* existing domain.
3. **The Linked List**: If a zone contains `alpha.com` and `gamma.com`, the NSEC record for `alpha.com` points to `gamma.com`. When queried for `beta.com`, the nameserver returns the `alpha.com -> gamma.com` NSEC record, proving that nothing exists between them.

## Mechanism of Action

The Zone Walking attack weaponises this transparent Linked List:

1. The attacker queries the root of the zone (e.g., `attack.er`) and requests its NSEC record.
2. The nameserver returns the NSEC record pointing to the first lexicographical subdomain (e.g., `admin.attack.er`).
3. The attacker then explicitly queries for the non-existent subdomain just prior to `admin.attack.er`, or simply queries `admin.attack.er` for its NSEC record, which points to the next subdomain (e.g., `api.attack.er`).
4. By continuously querying for the newly discovered domains, the attacker traverses the entire NSEC chain sequentially, yielding a 100% complete map of the zone without requiring a privileged AXFR (Zone Transfer) request.
