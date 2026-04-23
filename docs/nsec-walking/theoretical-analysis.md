# Theoretical Analysis: NSEC Zone Walking

## Source Linkage
This analysis is based on the findings documented in `/papers/zone_walking.md`, which identifies the NSEC record as an "accidental treasure map" for subdomains. The paper highlights that while DNSSEC ensures integrity, the mechanism for authenticated denial of existence facilitates full zone enumeration.

## Protocol Analysis: The "Linked List" Property
The simulation manipulates the **NSEC (Next Secure)** record as defined in **RFC 4033** and **RFC 4035**. The fundamental design of NSEC is to provide a cryptographically signed proof that a requested domain name does not exist.

To avoid the computational cost of "online signing" (signing responses on-the-fly), DNSSEC zones are pre-signed. NSEC records create a canonical, sorted chain of all existing resource records. 
- As noted in `/papers/zone_walking.md`, if a zone contains `mail.example.com` and `vpn.example.com`, any query for a name alphabetically between them (e.g., `test.example.com`) will return an NSEC record explicitly stating that `mail` is the current record and `vpn` is the **next** valid record in the zone.
- This "linked list" structure allows an attacker to discover the entire contents of a zone by iteratively querying for names that fall into the "gaps" between identified records.

## Privacy vs. Integrity Trade-off
The introduction of NSEC represents a historical compromise in DNS design. Integrity (ensuring a "No Such Domain" response hasn't been spoofed) was prioritized over Privacy (hiding the zone's internal structure). As `/papers/zone_walking.md` concludes, this leakage led directly to the adoption of **NSEC3 (RFC 5155)**, which replaced plaintext names with hashes, unknowingly setting the stage for subsequent availability vulnerabilities like the Encloser attack.
