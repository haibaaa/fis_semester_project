# Implementation Plan: Attacker Bandwidth Cost
**Vulnerability:** dnsbomb
**TOML Spec Reference:** `eval/spec/dnsbomb.toml`
**Metric File Reference:** `eval/evaluations/dnsbomb/attacker_bandwidth_cost.md`

## Data Source
- **Primary:** Attacker-side network traffic captured via `tcpdump` on the attacker container's egress interface during `dnsbomb.py` execution
- **Secondary / Validation:** `dnsbomb.py` process metrics (if available) such as socket send statistics or packet generation log
- **Rationale:** Direct packet capture of attacker egress provides unambiguous measurement of actual bandwidth consumed. This avoids inflations from protocol overhead or measurement artifacts.

## Collection Mechanism
- **Method:**
  1. Start `tcpdump` to capture attacker egress traffic (e.g., `tcpdump -i eth0 -w /tmp/attacker_capture.pcap`)
  2. Launch `dnsbomb.py` and allow it to run for its full attack duration (10 seconds per `dnsbomb.toml`)
  3. Stop `tcpdump` after attack completes
  4. Parse the capture file to extract total bytes transmitted during the attack window
  5. Compute average bandwidth as (total_bytes / attack_duration_seconds) * 8 / 1024 to convert to Kb/s
- **Sampling Frequency:** Packet-level capture; aggregate into 1-second bins for bandwidth time series
- **Collection Script:** `eval/impl/dnsbomb/collect_attacker_bandwidth_cost.py`

## Race Conditions & Timing Risks
- **Attack phase alignment:** `dnsbomb.py` may send setup packets (e.g., DNS queries to the reflector) before the timed attack window begins, inflating total bytes if not excluded.
  - *Mitigation:* Log the actual attack start and end times from the attacker process. Parse the attack output to identify when accumulation begins. Only count packets within the nominal attack interval.
- **Background traffic:** DNS stub queries, ARP, or other background traffic on the attacker container can inflate bandwidth.
  - *Mitigation:* Filter `tcpdump` to capture only UDP port 53 outbound traffic (or the ports used by the attack script). Verify in the capture file that the vast majority of packets are DNS-like (port 53).
- **Packet loss in capture:** `tcpdump` may drop packets under high load, understating true attacker bandwidth.
  - *Mitigation:* Enable non-blocking mode and increase the kernel buffer size (e.g., `-B 10000` for 10 MB buffer). Log any drop statistics from `tcpdump` output. If drops are observed, note them in the results and acknowledge the measurement as a lower bound.
- **Spoofed packets:** If the attacker spoofs source IP addresses, some spoofed packets may not traverse the standard egress path, causing them to be missed by `tcpdump`.
  - *Mitigation:* Verify that the target observes the same total byte count as the attacker reports. Discrepancy indicates loss or spoofing bypass. Document the finding.

## Output Schema
```csv
timestamp_utc,attack_run_id,total_bytes_captured,attack_duration_seconds,avg_bandwidth_kbps,bandwidth_time_series_json
2026-04-24T12:00:00Z,1,50000,10.05,39.7,"{ ""t0-1s"": 3.5, ""t1-2s"": 4.2, ""t2-10s"": 4.1 }"
2026-04-24T12:00:20Z,2,51200,10.02,40.8,"{ ""t0-1s"": 4.1, ""t1-2s"": 4.0, ""t2-10s"": 4.2 }"
```

## Required Python Libraries

```
scapy>=2.5.0             # packet parsing
struct                   # built-in; for binary data handling
datetime                 # built-in; for timestamps
csv                       # built-in; for output
subprocess               # built-in; for tcpdump invocation
json                     # built-in; for time-series export
```

## Visualisation Plan

- **Plot Type:** Time-series line chart (if multiple runs) or bar chart (single run average)
- **X-Axis:** Time (seconds) within the attack window
- **Y-Axis:** Attacker-side bandwidth (Kb/s)
- **Annotations:**
  - Horizontal reference line at paper's reported value: ~426 Kb/s (from `dnsbomb_paper.md`)
  - Actual observed average as text annotation: `"Measured avg: [X] Kb/s (Paper: ~426 Kb/s)"`
  - Baseline attacker bandwidth outside attack window (if captured for context)

## Acceptance Criteria

- **Bandwidth in expected range:** Average attacker bandwidth is 30–100 Kb/s (acknowledging lab may be smaller than Internet-scale experiments in the paper)
- **Stability:** Bandwidth time-series shows relatively constant rate throughout attack (coefficient of variation ≤ 30%)
- **Capture completeness:** Total bytes captured ≥ (expected_packet_rate × attack_duration × avg_packet_size) * 0.9
- **Port filtering:** ≥ 95% of captured packets are on UDP port 53 (confirming DNS specificity)
- **Attack alignment:** Attacker egress capture contains packets for the full attack_duration_s (10 seconds per TOML spec)
