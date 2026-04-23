# NSEC Zone Walking: Viva Defense Justification

## Architectural and Methodological Defenses

**Why evaluate NSEC when NSEC3 exists?**
*Methodological Baseline Justification:* NSEC3 was explicitly designed to patch the Zone Walking vulnerability inherent in NSEC. However, NSEC is still deployed in legacy systems and highly specific top-level domains. More importantly, understanding the privacy failure of NSEC is epistemologically required to understand the CPU exhaustion vulnerability of NSEC3. They represent the two extreme ends of the *Security-Privacy-Performance Trade-off*. Evaluating NSEC establishes the fundamental "why" behind the CVE-2023-50868 (NSEC3) architecture.

**Why use `ldns-zwalk` instead of writing a custom Python script?**
*Tooling Validity:* `ldns-zwalk` is a widely recognised, production-grade utility maintained by NLnet Labs (the creators of NSD and Unbound). Utilising industry-standard tooling removes the potential for "custom script implementation bugs" and ensures the empirical metrics (latency, records per second) reflect realistic, weaponised capabilities rather than unoptimised prototype code.

## The "Professor's Traps" (Anticipated Academic Inquisition)

**1. Q: "NSEC is obsolete. Why dedicate an entire evaluation phase to a vulnerability that was solved over a decade ago by RFC 5155?"**
*A:* "Because the 'solution'—NSEC3—introduced the CVE-2023-50868 CPU exhaustion vulnerability evaluated in the next phase. One cannot academically justify the high iteration counts and cryptographic complexity of NSEC3 without first proving the catastrophic privacy failure of NSEC. It establishes the causal chain of protocol evolution."

**2. Q: "You claim a discovery rate of ~68 records per second. Wouldn't rate limiting on the authoritative server prevent this?"**
*A:* "No, because the queries made during an NSEC walk are structurally identical to standard, legitimate NXDOMAIN queries. Any rate limiting aggressive enough to halt a slow, distributed zone walk would inherently cause unacceptable Denial of Service for benign clients requesting non-existent records."

**3. Q: "Does an attacker actually gain anything from knowing the domain names? It's just a name, not an exploit."**
*A:* "It provides an exact, comprehensive *Information Leakage Surface*. In modern infrastructure, domain names like `staging-api.internal.company.com` immediately reveal network topology, potential unpatched testing environments, and third-party vendor integrations. It reduces the attacker's reconnaissance phase from stochastic brute-forcing to deterministic enumeration."

**4. Q: "Why is AXFR restricted if NSEC allows anyone to dump the zone anyway?"**
*A:* "That is precisely the paradox this research highlights. AXFR (Zone Transfer) was restricted by administrators to prevent zone mapping. NSEC was introduced by cryptographers to secure the DNS. The intersection of these two uncoordinated decisions inadvertently created a protocol-compliant backdoor to bypass the AXFR restrictions."
