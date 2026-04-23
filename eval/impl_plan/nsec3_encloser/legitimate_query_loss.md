# Implementation Plan: Legitimate Query Loss
**Vulnerability:** nsec3_encloser
**TOML Spec Reference:** `eval/spec/nsec3_encloser.toml`
**Metric File Reference:** `eval/evaluations/nsec3_encloser/legitimate_query_loss.md`

## Data Source
- **Primary:** DNS query results from a benign-query probe running concurrently during the attack; success/failure/timeout outcomes logged per query
- **Secondary / Validation:** Resolver-side query logs from unbound's log facility (if configured) showing query-response pairs and timeouts
- **Rationale:** Client-side measurement of benign query outcomes directly operationalises the impact of resolver resource exhaustion on legitimate traffic. Secondary resolver logs validate that failures are due to resolver overload rather than network conditions.

## Collection Mechanism
- **Method:** Run a separate benign-query thread/process that issues non-cached DNS queries to the victim resolver at a fixed rate (e.g., 10 QPS) for the duration of the attack plus 10s pre/post-attack buffer. Log each query's outcome (success, timeout, connection refused). Compute the loss rate as (failures / total_queries) during the attack window.
- **Sampling Frequency:** One query outcome per benign query issued; 10 QPS × 60s = 600 benign probes during attack
- **Collection Script:** `eval/impl/nsec3_encloser/collect_legitimate_query_loss.py`

## Race Conditions & Timing Risks
- **Timeout selection bias:** If benign queries use a timeout that is too long, they will not register as failures even if the resolver is overloaded. If too short, transient network delay will be misclassified as resolver failure.
  - *Mitigation:* Use a deterministic timeout of 2 seconds (conservative; gives resolver time to respond even under load). Document the timeout value. Run a baseline test without attack to measure the timeout's false-positive rate.
- **Retry semantics:** DNS clients often retry failed queries automatically. The collection script must distinguish between a primary query attempt and a retry; only count the primary attempt.
  - *Mitigation:* Issue queries sequentially from a single thread with explicit 1-query-at-a-time semantics. Do not enable client-side retry logic. Implement retry only in the collection script for infrastructure tests (e.g., container health checks), not for the main benign workload.
- **Cache effects:** If benign queries hit the resolver's cache, they will respond quickly and not reflect the resolver's overload state.
  - *Mitigation:* Ensure all benign probes are for uncached domains. Use randomised subdomains (e.g., `random_uuid.test.attack.er`) or use NSEC3-signed names that are not in the cache by design.
- **Attack traffic timing:** The attacker may not start exactly at the specified time, leading to misalignment between the attack_duration_s and the loss measurement window.
  - *Mitigation:* Start the attack and benign-query probe with explicit synchronisation. Log the actual attack start time from the attacker's perspective and the benign probe start time. Align results post-hoc if they drift.

## Output Schema
```csv
timestamp_utc,elapsed_seconds_from_start,benign_query_id,benign_query_domain,query_outcome,response_time_ms,attack_phase
2026-04-24T12:00:00Z,0,1,random_001.test.attack.er,success,45,baseline
2026-04-24T12:00:10Z,10,100,random_100.test.attack.er,timeout,2000,attack_active
2026-04-24T12:00:35Z,35,300,random_300.test.attack.er,failure_connection_refused,0,attack_active
2026-04-24T12:01:10Z,70,600,random_600.test.attack.er,success,120,post_attack
```

Aggregated summary:
```csv
phase,total_queries,successful_queries,failed_queries,loss_rate_percent
baseline,50,50,0,0.0
attack_active,600,570,30,5.0
post_attack,50,50,0,0.0
```

## Required Python Libraries

```
dnspython>=2.4.0         # DNS query issuance and result parsing
threading                # built-in; for concurrent benign-query thread
time                     # built-in; for timing and timeout
datetime                 # built-in; for ISO 8601 timestamps
csv                       # built-in; for output writing
subprocess               # built-in; for attack process management
```

## Visualisation Plan

- **Plot Type:** Stacked bar chart showing query outcomes by phase (baseline, attack, post-attack)
- **X-Axis:** Phase (baseline | attack_active | post_attack)
- **Y-Axis:** Count of queries (successful as green, failures as red)
- **Annotations:**
  - Numerical loss rate as a percentage label above each bar
  - Theoretical reference line: "Paper prediction: 2.7%–30% loss rate (nsec3_attack_paper.md)"
  - Text annotation: "Measured loss rate during attack: [X]%"

## Acceptance Criteria

- **Baseline stability:** Loss rate during pre-attack baseline ≤ 2% (confirming that the resolver is healthy before attack)
- **Attack-window loss:** Loss rate during attack window > 0% and ≤ 35% (confirming non-zero impact, aligned with paper's 2.7–30% range)
- **Query completeness:** Total benign queries issued during attack ≥ 500 (ensuring statistical significance)
- **Recovery:** Loss rate post-attack returns to ≤ 2% within 10 seconds
- **Data quality:** All query outcomes are properly classified and timestamped; no missing data rows
