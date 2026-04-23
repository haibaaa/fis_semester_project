# Implementation Plan: CPU Spike
**Vulnerability:** nsec3_encloser
**TOML Spec Reference:** `eval/spec/nsec3_encloser.toml`
**Metric File Reference:** `eval/evaluations/nsec3_encloser/cpu_spike.md`

## Data Source
- **Primary:** `docker stats --no-stream --format='{{json .}}'` sampled at 1 Hz from the `victim-resolver` container during attack execution
- **Secondary / Validation:** Process-level telemetry from `/proc/stat` inside the resolver container (if accessible via `docker exec`)
- **Rationale:** Docker stats provides system-level CPU utilisation percentage that integrates all resolver activity. High-frequency sampling captures transient spikes that correlate with the attack window.

## Collection Mechanism
- **Method:** Start attack via `docker compose exec attacker python3 /usr/local/bin/attack.py --rate 500 --duration 60`, concurrently poll Docker stats at 1 Hz into a time series, capture both pre-attack baseline and attack-window utilisation
- **Sampling Frequency:** 1 Hz (one measurement per second) for 70 seconds total (10s pre-attack, 60s attack, 0s post-attack buffer)
- **Collection Script:** `eval/impl/nsec3_encloser/collect_cpu_spike.py`

## Race Conditions & Timing Risks
- **Container startup lag:** Victim-resolver and attacker containers must be healthy and reachable before attack begins. Slow DNS resolution during startup can cause false-positive CPU elevation before the real attack.
  - *Mitigation:* Pre-run container health checks via `docker compose exec victim-resolver nslookup localhost`. Wait 5 seconds after compose up before starting the attacker.
- **Measurement lag:** `docker stats` may be delayed relative to actual CPU events due to kernel sampling intervals.
  - *Mitigation:* Correlate Docker stats with resolver process telemetry for secondary validation. Document the sampling delay observed.
- **Host contention:** Background container noise, Docker daemon activity, or kernel scheduling can elevate baseline CPU without the attack contributing.
  - *Mitigation:* Run the lab on an otherwise quiet host. Measure baseline CPU for 10 seconds before attack; treat any elevation above baseline + 5% as potentially artifact rather than signal.
- **Multi-core accounting:** CPU percentage is reported as `cpu_percent`, which may average across cores. A single-core saturation may be masked if other cores are idle.
  - *Mitigation:* Inspect the raw container CPU stats for `cpu_stats.cpu_usage.total_usage` and `cpu_stats.system_cpu_usage` to compute per-core equivalent. Log both percentage and raw instruction counts.

## Output Schema
```csv
timestamp_utc,elapsed_seconds_from_start,cpu_percent_utilisation,memory_usage_mb,attack_phase
2026-04-24T12:00:00Z,0,5.2,128,baseline
2026-04-24T12:00:05Z,5,6.1,129,baseline
2026-04-24T12:00:10Z,10,72.4,135,attack_active
2026-04-24T12:00:35Z,35,89.7,145,attack_active
2026-04-24T12:01:10Z,70,6.3,128,post_attack
```

## Required Python Libraries

```
docker>=6.0.0            # docker client for stats and exec commands
subprocess               # built-in; for shell integration
json                     # built-in; for Docker stats parsing
time                     # built-in; for timing
datetime                 # built-in; for ISO 8601 timestamps
```

## Visualisation Plan

- **Plot Type:** Time-series line chart with shaded attack window
- **X-Axis:** Time (seconds elapsed from measurement start)
- **Y-Axis:** CPU utilisation (%)
- **Annotations:**
  - Vertical dashed lines at attack start (10s) and attack end (70s)
  - Horizontal reference line at 72% (derived from "72x CPU increase" theoretical claim if baseline is ~1%)
  - Shaded region (light grey) marking the 60s attack window
  - Text annotation: `"Theoretical expectation: 72x CPU amplification (nsec3_attack_paper.md)"`
  - Text annotation: `"Baseline CPU: [measured]%, Peak CPU during attack: [measured]%"`

## Acceptance Criteria

- **Attack onset detection:** CPU utilisation rises to ≥ 50% within 5 seconds of attack start (accounting for tool startup lag)
- **Sustained elevation:** CPU remains ≥ 70% for at least 30 continuous seconds during the 60s attack window
- **Peak amplitude:** Maximum observed CPU during attack is ≥ 80% (validating the saturation claim from nsec3_attack_paper.md)
- **Baseline stability:** Pre-attack CPU remains ≤ 15% for the 10s baseline interval
- **Post-attack recovery:** CPU returns to baseline (≤ 15%) within 5 seconds after attack_duration_s ends
- **Data completeness:** Time series has ≥ 68 samples (i.e., ≥ 68 seconds of 1 Hz sampling)
