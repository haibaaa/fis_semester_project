# Implementation Plan: Hash Computation Cost
**Vulnerability:** nsec3_encloser
**TOML Spec Reference:** `eval/spec/nsec3_encloser.toml`
**Metric File Reference:** `eval/evaluations/nsec3_encloser/hash_computation_cost.md`

## Data Source
- **Primary:** Per-query resolver response time measured from the attacker's perspective under identical network and load conditions, with queries segregated into benign (NSEC3 hashing not triggered) and adversarial (NSEC3 hashing required) categories
- **Secondary / Validation:** Resolver process-level timing via `/proc/[pid]/stat` and `perf` profiling (if available in the container)
- **Rationale:** The differential response time between adversarial queries (which trigger NSEC3 validation) and benign queries (which do not) isolates the hash computation overhead. This operationalises the asymmetry described in the paper.

## Collection Mechanism
- **Method:** Issue two parallel streams of queries to the victim resolver: (1) benign queries for cached domains, and (2) adversarial queries for non-existent NSEC3-signed domains. Measure response time for each query. Compute the per-query delta as (adversarial_response_time - benign_response_time). Repeat under low-rate (non-saturating) conditions to isolate hash cost from contention.
- **Sampling Frequency:** One response time per query; issue 100–200 queries in each category at 5 QPS (to avoid saturation and network queueing)
- **Collection Script:** `eval/impl/nsec3_encloser/collect_hash_computation_cost.py`

## Race Conditions & Timing Risks
- **Network jitter:** Single-query response time can be inflated by transient network delay, cache-miss timing, or DNS retransmission.
  - *Mitigation:* Issue multiple queries per category and compute the mean. Use a fixed inter-query interval (5 QPS) to stabilise queuing delay. Run the test multiple times and report variance.
- **Baseline-vs-adversarial separation:** Ensuring that benign queries truly avoid NSEC3 hashing while adversarial queries trigger it requires careful domain selection.
  - *Mitigation:* Benign queries should target domains that exist in the zone or the resolver cache (e.g., SOA, NS records). Adversarial queries should target non-existent domains that force the resolver to construct NSEC3 proofs. Document the query targets used.
- **Cold-cache effect:** If the resolver cache is cold, response time will be inflated for all queries, masking the hash cost differential.
  - *Mitigation:* Run a warm-up phase of 50 queries before measurement to populate the cache. Verify that warm-up benign response times stabilise before measurement begins.
- **Resolver scheduling:** The resolver may batch or prioritise queries, introducing variance in observed response times.
  - *Mitigation:* Issue queries sequentially with explicit inter-query timing. Log the resolver's query queue depth if observable (e.g., from unbound logs).

## Output Schema
```csv
timestamp_utc,query_id,query_type,query_domain,response_time_ms,hash_triggered
2026-04-24T12:00:00Z,1,benign,www.attack.er,5.2,no
2026-04-24T12:00:01Z,2,benign,www.attack.er,4.8,no
2026-04-24T12:00:02Z,11,adversarial,nonexistent.attack.er,45.3,yes
2026-04-24T12:00:03Z,12,adversarial,nonexistent.attack.er,47.1,yes
```

Aggregated summary:
```csv
query_type,count,mean_response_time_ms,std_dev_ms,min_ms,max_ms
benign,100,5.1,1.2,3.5,8.9
adversarial,100,46.2,3.8,40.1,56.7
delta_per_query_ms,,,41.1,,
```

## Required Python Libraries

```
dnspython>=2.4.0         # DNS query issuance
time                     # built-in; for millisecond-precision timing
statistics               # built-in; for mean/stdev computation
datetime                 # built-in; for timestamps
csv                       # built-in; for output
```

## Visualisation Plan

- **Plot Type:** Box plot or violin plot showing response time distribution for benign vs. adversarial queries
- **X-Axis:** Query type (benign | adversarial)
- **Y-Axis:** Response time (milliseconds)
- **Annotations:**
  - Mean response time as a horizontal line or text label for each category
  - Computed delta (adversarial mean - benign mean) displayed as text annotation
  - Theoretical reference: "Per-query hash overhead predicted from iteration count and label depth (nsec3_attack_paper.md § 4.4)"
  - Text annotation: "Measured per-query overhead: [X] ms (or [Y] µs = [Z] SHA-1 hashes at [rate])"

## Acceptance Criteria

- **Benign baseline:** Mean benign-query response time ≤ 20 ms (confirming low overhead for non-hashing queries)
- **Adversarial elevation:** Mean adversarial-query response time ≥ 30 ms (demonstrating material hash overhead)
- **Delta significance:** Mean hash cost delta ≥ 20 ms per query (confirming the overhead is substantial relative to network RTT)
- **Measurement stability:** Coefficient of variation for each query type ≤ 25% (confirming reproducible per-query overhead)
- **Query completeness:** At least 100 queries per category (ensuring statistical significance)
- **Hash correlation:** Adversarial queries with hash_triggered=yes have consistently higher response times than benign queries
