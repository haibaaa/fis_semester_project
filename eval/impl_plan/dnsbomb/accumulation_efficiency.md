# Implementation Plan: Accumulation Efficiency
**Vulnerability:** dnsbomb
**TOML Spec Reference:** `eval/spec/dnsbomb.toml`
**Metric File Reference:** `eval/evaluations/dnsbomb/accumulation_efficiency.md`

## Data Source
- **Primary:** Reflector-side packet capture showing outbound queries to upstream authoritative servers, combined with attack-side spoofed query captures showing inbound queries received by the reflector
- **Secondary / Validation:** Reflector logs (if available) from unbound showing query aggregation statistics or cache hit rates
- **Rationale:** Query aggregation is the mechanism by which the reflector converts many incoming queries into fewer outgoing queries. Measuring this ratio directly operationalises the packet-number concentration efficiency (PCE).

## Collection Mechanism
- **Method:**
  1. Start packet capture on the reflector's ingress (inbound from attacker) and egress (outbound to upstream authoritative servers) interfaces
  2. Launch the attack via `dnsbomb.py`
  3. Stop capture after attack completes
  4. Parse the captures:
     - Inbound: Count unique DNS queries (by question section) received from the attacker during the accumulation window
     - Outbound: Count unique DNS queries sent from the reflector to the upstream authoritative server during the same window
  5. Compute aggregation ratio as (inbound_queries / outbound_queries)
- **Sampling Frequency:** Packet-level; aggregate DNS queries per 100 ms window if needed
- **Collection Script:** `eval/impl/dnsbomb/collect_accumulation_efficiency.py`

## Race Conditions & Timing Risks
- **Query deduplication vs. aggregation:** DNS caches/resolvers may deduplicate identical queries via internal pending query tables. Capturing only the first query reduces the apparent inbound count.
  - *Mitigation:* Count all inbound query packets (before deduplication) and all outbound queries (after aggregation). The ratio represents effective aggregation as experienced by the reflector's packet transmission logic.
- **Retransmission on timeout:** If the upstream server does not respond quickly, the reflector may retransmit. This inflates the outbound count.
  - *Mitigation:* Filter retransmissions by identifying duplicate queries with identical transaction IDs within a short time window. Count only the first transmission per unique query. Separately report retransmission frequency if elevated.
- **Cache hit bias:** If the reflector has prior cached responses for the queried domains, it will not emit upstream queries, artificially reducing the ratio.
  - *Mitigation:* Ensure attack queries target previously unseen domains (randomised subdomains). Pre-flush the reflector cache before the attack if the resolver supports cache clearing. Document cache state as of test start.
- **Bidirectional capture complexity:** Parsing inbound and outbound captures with precise timing alignment requires careful synchronisation.
  - *Mitigation:* Use packet timestamps (microsecond precision) to correlate inbound and outbound queries. Log any timing drift between the two capture interfaces.

## Output Schema
```csv
timestamp_utc,attack_run_id,inbound_queries_counted,outbound_queries_counted,accumulation_ratio_pce,aggregation_window_s,attack_phase
2026-04-24T12:00:00Z,1,5000,50,100,5.0,accumulation
2026-04-24T12:00:05Z,1,500,450,1.1,0.05,pulse_concentration
2026-04-24T12:00:05Z,1,5500,500,11,10.05,full_attack
```

## Required Python Libraries

```
scapy>=2.5.0             # packet parsing and DNS question extraction
collections              # built-in; for Counter, defaultdict
datetime                 # built-in; for timestamps
csv                       # built-in; for output
subprocess               # built-in; for tcpdump invocation
re                       # built-in; for DNS query parsing
```

## Visualisation Plan

- **Plot Type:** Bar chart or histogram showing aggregation ratios at different phases (accumulation, pulse concentration, full attack)
- **X-Axis:** Attack phase or time window
- **Y-Axis:** Aggregation ratio (PCE)
- **Annotations:**
  - Theoretical reference line for maximum PCE based on resolver buffer/aggregation window size
  - Text annotation showing inbound vs. outbound query counts for each phase
  - Reference to paper: `"Query aggregation mechanism (dnsbomb_paper.md § Analysis of DNS Query Aggregation Mechanism)"`

## Acceptance Criteria

- **Aggregation detection:** Full-attack aggregation ratio (PCE) ≥ 5 (i.e., at least 5 inbound queries per outbound query), confirming material aggregation
- **Phase differentiation:** Pulse-concentration phase shows higher aggregation ratio (narrower window, more pending queries) than full-attack average
- **Query count significance:** Total inbound queries during accumulation ≥ 1000 (ensuring statistical significance)
- **Outbound consistency:** Outbound query count is consistent with expected attack rate (50 QPS × accumulation_window_s)
- **Cache validation:** Pre-attack cache state is documented and either cold or explicitly accounted for in the ratio
