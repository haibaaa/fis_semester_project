# Implementation Plan: Saturation Threshold
**Vulnerability:** nsec3_encloser
**TOML Spec Reference:** `eval/spec/nsec3_encloser.toml`
**Metric File Reference:** `eval/evaluations/nsec3_encloser/saturation_threshold.md`

## Data Source
- **Primary:** CPU utilisation time series from `docker stats` sampled at 1 Hz, collected for each attack rate in a QPS sweep (50, 100, 150, ..., 500, 550+ QPS)
- **Secondary / Validation:** Resolver query log (if available) showing received QPS per test run to confirm attack rates were achieved
- **Rationale:** By executing multiple attack runs at increasing rates and observing when CPU first reaches 90%, we isolate the saturation threshold without requiring manual binary search.

## Collection Mechanism
- **Method:** Execute a QPS sweep: start attack at low rate (e.g., 50 QPS), run for 30 seconds, record peak CPU. Increment attack rate by 50 QPS and repeat until peak CPU ≥ 90%. For each rate, store the rate and observed peak CPU. Interpolate or narrow search around the crossing point if needed.
- **Sampling Frequency:** CPU stats at 1 Hz during each 30s test run; run duration is ~6–10 test iterations depending on crossing point
- **Collection Script:** `eval/impl/nsec3_encloser/collect_saturation_threshold.py`

## Race Conditions & Timing Risks
- **Container state carryover:** If the resolver is not fully reset between test runs, prior state (cached records, connection tables) can affect the next run's results.
  - *Mitigation:* Restart the resolver container between each QPS test (or flush resolver cache if that command is available). Verify via container health check that the resolver is responsive before starting each attack.
- **QPS granularity:** A coarse QPS increment (e.g., 100 QPS steps) can miss the exact crossing point. Too fine a granularity (e.g., 1 QPS) will require many test iterations.
  - *Mitigation:* Use 50 QPS increments for initial sweep; if crossing point is found, narrow to ±25 QPS or ±10 QPS around the boundary to refine the threshold.
- **Attack startup lag:** The attack script may take a few seconds to reach its full QPS rate, causing the first few seconds of measurement to underestimate CPU.
  - *Mitigation:* Discard the first 5 seconds of each test run's CPU samples. Use the remaining 25s to compute peak CPU.
- **Host contention:** Background activity on the host can elevate CPU, shifting the apparent saturation threshold upward.
  - *Mitigation:* Run the sweep on a quiet host. Log host CPU and memory usage for context. If contention is observed, repeat the sweep.

## Output Schema
```csv
timestamp_utc,test_run,attack_qps_requested,actual_attack_qps,duration_seconds,peak_cpu_percent,mean_cpu_percent,cpu_90pct_crossing
2026-04-24T12:00:00Z,1,50,48,30,12.5,9.2,no
2026-04-24T12:01:00Z,2,100,102,30,28.3,25.1,no
2026-04-24T12:02:00Z,3,150,147,30,45.6,42.3,no
2026-04-24T12:03:00Z,4,200,198,30,62.1,58.9,no
2026-04-24T12:04:00Z,5,250,252,30,75.3,71.2,no
2026-04-24T12:05:00Z,6,300,298,30,88.7,84.1,no
2026-04-24T12:06:00Z,7,350,351,30,91.2,87.6,yes
```

Aggregated summary:
```csv
saturation_metric,value,unit
qps_threshold_90pct_cpu,340,QPS
interpolated_threshold_90pct_cpu,325,QPS
confidence_interval_lower,300,QPS
confidence_interval_upper,350,QPS
threshold_crossing_run,7,run_number
```

## Required Python Libraries

```
docker>=6.0.0            # docker client for stats and exec
subprocess               # built-in; for attack process management
json                     # built-in; for Docker stats parsing
time                     # built-in; for timing
datetime                 # built-in; for timestamps
statistics               # built-in; for mean/peak computation
```

## Visualisation Plan

- **Plot Type:** Line chart showing peak CPU vs. attack QPS, with a highlighted crossing point
- **X-Axis:** Attack rate (QPS)
- **Y-Axis:** Peak CPU utilisation (%)
- **Annotations:**
  - Horizontal reference line at 90% CPU (saturation threshold)
  - Vertical line at the crossing QPS (e.g., 325 QPS)
  - Filled circle marking the first test where peak CPU ≥ 90%
  - Shaded confidence interval (if interpolation was used)
  - Text annotation: `"Saturation threshold: ~[X] QPS (paper reference: CVE-2023-50868 § 4.5)"`

## Acceptance Criteria

- **Threshold identification:** The saturation threshold (first QPS where peak CPU ≥ 90%) must be identified within the range predicted by the paper: "low hundreds QPS" (i.e., 100–500 QPS)
- **QPS coverage:** At least 6 test runs spanning QPS values from 50 to the crossing point
- **Monotonicity:** Peak CPU is non-decreasing as QPS increases (i.e., no anomalous drops indicating test instability)
- **Sub-saturation baseline:** The lowest-QPS test (50 QPS) must show peak CPU ≤ 30% (confirming no saturation at very low rates)
- **Convergence:** If interpolation is used to narrow the crossing point, the refined threshold is within ±50 QPS of the initial crossing
- **Repeatability:** Running the threshold sweep twice yields threshold estimates within 50 QPS of each other (confirming acceptable variance)
