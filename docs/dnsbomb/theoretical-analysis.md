# DNSBOMB: Theoretical Analysis

## Source Linkage

The theoretical foundation for the DNSBOMB vulnerability (CVE-2024-25617) is derived explicitly from the primary source literature, `/papers/dnsbomb_paper.md`. The attack demonstrates a novel pulsing Denial-of-Service (DoS) vector by abusing the fundamental reliability mechanisms of the DNS protocol.

## Protocol Analysis

DNSBOMB exploits three distinct protocol-level features defined across several RFCs:

1. **Query Aggregation (RFC 1034 / RFC 8799)**: DNS resolvers consolidate identical queries from multiple clients into a single upstream request to reduce authoritative server load. When the upstream response arrives, the resolver duplicates it and responds to all waiting clients simultaneously.
2. **EDNS0 Amplification (RFC 6891)**: The Extension Mechanisms for DNS (EDNS) allow UDP payload sizes up to 4,096 bytes. By setting the EDNS0 option in the spoofed queries, the attacker ensures the resolver prepares a massive response buffer.
3. **Connection Timeout (RFC 1035)**: Recursive resolvers hold pending queries for a predefined timeout (typically 10 seconds in Unbound) before returning a SERVFAIL.

## Mechanism of Action

The DNSBOMB attack orchestrates these mechanisms in three phases:

1. **Ka-me (Accumulation)**: The attacker sends $N$ spoofed queries (acting as the victim) at a low, covert rate to the resolver. Because these queries target the same attacker-controlled domain, the resolver's query aggregation mechanism collapses them into a single pending transaction.
2. **Ha-me (Amplification)**: The resolver sends the single query to the attacker's authoritative nameserver. The nameserver intentionally delays its response, holding the resolver's transaction open. During this time, the resolver caches all $N$ incoming spoofed queries.
3. **HA!!! (Concentration)**: Just before the resolver's 10-second timeout expires, the authoritative nameserver responds with a large, 4,096-byte EDNS0 payload. The resolver processes this response and instantaneously "fast-returns" it to all $N$ spoofed clients (the victim). 

This transforms a slow, low-bandwidth trickle of attacker queries into an overwhelming, instantaneous burst of traffic at the victim, generating multi-order-of-magnitude Bandwidth Amplification Factors (BAF).
