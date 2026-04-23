# Theoretical Analysis: NSEC3-Encloser (CVE-2023-50868)

## Source Linkage
This analysis is based on the research in `/papers/nsec3_attack_paper.md`, titled *"Attacking with Something That Does Not Exist: ‘Proof of Non-Existence’ Can Exhaust DNS Resolver CPU"*. The paper provides the first evaluation of the performance impact of NSEC3 records on DNS resolvers, demonstrating a significant increase in CPU instruction counts.

## Protocol Analysis: Exploiting RFC 5155
The attack manipulates the **NSEC3 (Next Secure version 3)** protocol as defined in **RFC 5155**. NSEC3 was designed to mitigate the zone enumeration (privacy) vulnerability of NSEC by replacing plaintext names with hashed labels. 

The simulation exploits the **Authenticated Denial of Existence** mechanism:
- When a resolver receives an NSEC3 response for a non-existent name, it must verify the proof. 
- According to **RFC 5155**, a full proof requires three components: the **closest encloser**, proof that the **"next closer"** name does not exist, and proof that no **wildcard** record exists at the closest encloser.
- This verification process requires the resolver to iteratively compute SHA-1 hashes to match the received NSEC3 records against the labels of the queried domain.

## Mechanism: SHA-1 Iteration Cost
The core of the vulnerability lies in the **computational asymmetry** between the authoritative server and the validating resolver.
- **Iteration Count:** NSEC3 supports multiple hash iterations to make offline dictionary attacks harder. However, as noted in `/papers/nsec3_attack_paper.md`, these extra iterations (set to 150 in our simulation) create a substantial load on the resolver, which must compute the hash for every label in a potentially deeply nested sub-domain (e.g., `a.a.a...attack.er`).
- **Salt Length:** The addition of a salt value creates an additional input block for the SHA-1 function. Since blocks are processed sequentially, a longer salt (16 bytes in our simulation) further increases the calculation time per iteration.
- **Resulting Load:** As documented in the paper, even if a resolver follows RFC 5155 recommendations, the NSEC3-encloser attack can create a **72x increase** in CPU instruction counts.
