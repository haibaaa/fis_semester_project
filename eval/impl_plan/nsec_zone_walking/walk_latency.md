# Implementation Plan: Walk Latency
**Vulnerability:** nsec_zone_walking
**TOML Spec Reference:** `eval/spec/nsec_zone_walking.toml`
**Metric File Reference:** `eval/evaluations/nsec_zone_walking/walk_latency.md`

## Data Source
- **Primary:** stdout and stderr from `ldns-zwalk` executed within the attacker container via `docker exec`
- **Secondary / Validation:** DNS request/response timing inferred from zone-walk console output
- **Rationale:** `ldns-zwalk` is the authoritative tool specified in both the TOML lab configuration and the zone-walk documentation. Direct subprocess measurement of its wall-clock execution captures end-to-end enumeration latency without requiring external instrumentation.

## Collection Mechanism
- **Method:** Python subprocess invocation with `time.perf_counter()` bracketing; parse `ldns-zwalk` stdout for recovered label count
- **Sampling Frequency:** Single measurement per walk invocation; no continuous polling
- **Collection Script:** `eval/impl/nsec_zone_walking/collect_walk_latency.py`

## Race Conditions & Timing Risks
- **Docker container startup lag:** The `ldns-zwalk` binary must exist and be executable before the timer starts. Dockerfile build artifacts or dynamic installation can introduce variable latency.
  - *Mitigation:* Pre-verify container is running with `docker inspect --format='{{.State.Running}}'`. Build the attacker image prior to measurement.
- **DNS retransmission jitter:** NSEC chain traversal may experience packet loss on the isolated lab network, triggering retries that inflate latency.
  - *Mitigation:* Run the walk multiple times and report both mean and variance. Document the lab network conditions.
- **Tool initialization overhead:** Python subprocess spawn, binary relocation, and symbol loading are proportionally large for short-running operations.
  - *Mitigation:* Measure tool startup independently and subtract if needed for pure-protocol latency; report as-measured end-to-end latency in the primary result.

## Output Schema
```csv
timestamp_utc,start_time_epoch_s,end_time_epoch_s,elapsed_seconds,labels_recovered,walk_status
2026-04-24T12:00:00Z,1713960000.123,1713960005.456,5.333,18,success
```

## Required Python Libraries

```
dnspython>=2.4.0         # DNS query parsing if needed for secondary validation
subprocess               # built-in; for docker exec invocation
time                     # built-in; for high-resolution wall-clock timing
json                     # built-in; for structured output
datetime                 # built-in; for ISO 8601 timestamps
```

## Visualisation Plan

- **Plot Type:** Scatter plot or single-run bar chart with error bars (if multiple runs)
- **X-Axis:** Run number or label count (if multiple runs with varying zone sizes)
- **Y-Axis:** Elapsed seconds
- **Annotations:** 
  - Horizontal reference line at the theoretical lower bound from `zone_walking.md`: e.g., "Expected: O(N) scaling, ~milliseconds per label"
  - Text annotation citing paper source: `"Empirical reference: zone_walking.md § 3"`

## Acceptance Criteria

The walk must complete successfully with:
- **Non-zero elapsed time:** Measured duration > 0 seconds
- **Label count matches lab zone:** Recovered label count equals or closely approximates the 18 labels defined in `nsec_zone_walking.toml` (accounting for SOA, NS, and DNSKEY records)
- **Temporal consistency:** Elapsed time is stable across runs (coefficient of variation < 20%) when network conditions are held constant
- **Exit status:** `ldns-zwalk` returns exit code 0
