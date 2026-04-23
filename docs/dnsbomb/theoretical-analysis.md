# Theoretical Analysis: DNSBOMB (CVE-2024-25617)

## Source Linkage
This analysis is based on the research in `/papers/dnsbomb_paper.md`, titled *"DNSBOMB: A New Practical-and-Powerful Pulsing DoS Attack Exploiting DNS Queries-and-Responses"*. The paper reveals how inherent availability and security mechanisms in DNS can be transformed into malicious attack vectors.

## Protocol Analysis: Manipulating RFC 1035 & 6891
The DNSBOMB attack exploits three primary DNS mechanisms across the resolution lifecycle:

1. **DNS Timeout (Availability):** Exploits the fact that resolvers (per RFC 1035) wait for a period (typically 1-10s) before terminating a query. This provides the "Accumulation Window" (TA) needed to collect energy.
2. **Query Aggregation (Security):** To prevent birthday attacks (cache poisoning), resolvers collapse identical pending queries into a single upstream request. DNSBOMB abuses this to amplify a large number of client queries using only a few nameserver packets.
3. **EDNS0 (Scalability):** Manipulates **RFC 6891** to set a 4,096-byte buffer size. This allows a small ~100B query to be amplified into a massive ~4KB response.

## Mechanisms: The Pulsing Cycle
As documented in `/papers/dnsbomb_paper.md`, the attack proceeds in three distinct phases:

- **Ka-me (Accumulate):** The attacker sends $N$ queries at a low rate, spoofing the target IP. The resolver's timeout holds them all pending.
- **Ha-me (Amplify):** Query aggregation ensures the nameserver only sees 1 upstream query. The nameserver responds with a maximum-size EDNS0 payload (4,096 bytes).
- **HA!!! (Concentrate):** The attacker-controlled nameserver "delicately holds" the response until just before the resolver's timeout. When finally released, the "Response Fast-Returning" mechanism causes the resolver to burst ALL $N$ responses to the target simultaneously.

## Bandwidth Amplification Factor (BAF)
The paper defines the theoretical BAF using three concentration efficiencies:
- **PCE (Packet Number):** $PV / PA \approx 1.0$ (one response per query).
- **SCE (Packet Size):** $SV / SA \approx 4096 / 80 \approx 51x$ (EDNS0 amplification).
- **TCE (Time Concentration):** $TA / TV \approx 10s / 0.05s = 200x$ (Burst vs Accumulation time).
- **Total BAF:** $PCE \times SCE \times TCE \approx 10,200x$.
