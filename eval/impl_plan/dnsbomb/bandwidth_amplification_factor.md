# Implementation Plan: Bandwidth Amplification Factor
**Vulnerability:** dnsbomb
**TOML Spec Reference:** `eval/spec/dnsbomb.toml`
**Metric File Reference:** `eval/evaluations/dnsbomb/bandwidth_amplification_factor.md`

## Data Source
- **Primary:** Packet capture via `tcpdump` on the attacker egress interface and target ingress interface, post-processed to extract per-interval bandwidth and compute the ratio
- **Secondary / Validation:** Attacker-side traffic trace from `dnsbomb.py` log output (if it reports transmitted packet count and size)
- **Rationale:** Packet captures at both source and destination provide ground truth for bandwidth without relying on resolver instrumentation. Post-processing can align the measurement window with the pulse concentration phase to compute the true BAF.

## Collection Mechanism
- **Method:** 
  1. Start `tcpdump` on attacker container egress (outbound packets) and target container ingress (inbound packets) in the background
  2. Launch `dnsbomb.py` on the attacker
  3. Wait for pulse to complete (approximately 10s accumulation + 0.05s pulse)
  4. Stop `tcpdump` and post-process both captures to compute:
     - Attacker-side total bytes sent during the run
     - Target-side total bytes received during the run
     - Extract the peak inbound bandwidth at the target during the pulse window
     - Compute BAF = (peak_target_bandwidth_Mbps) / (average_attacker_bandwidth_Kbps)
- **Sampling Frequency:** Packet-level in `tcpdump` (every packet is a sample); aggregate into 100 ms time bins for bandwidth computation
- **Collection Script:** `eval/impl/dnsbomb/collect_bandwidth_amplification_factor.py`

## Race Conditions & Timing Risks
- **Packet capture startup lag:** `tcpdump` may take a fraction of a second to initialize and may drop initial packets.
  - *Mitigation:* Start `tcpdump` at least 1 second before launching `dnsbomb.py`. Verify that the capture files are non-empty and contain packets from the expected time window.
- **Pulse detection misalignment:** The concentration phase (pulse) is brief (50 ms in the paper). If the measurement window is not aligned with this burst, the BAF will be substantially understated.
  - *Mitigation:* Parse `tcpdump` output to identify the high-bandwidth window at the target (e.g., bandwidth > 100 Mb/s for ≥ 50 ms). Compute BAF using the actual pulse window, not a fixed time interval.
- **Attacker-side traffic includes setup/teardown:** DNS spoofed packets generated during attack setup (before accumulation) or teardown (after pulse) can inflate average attacker bandwidth.
  - *Mitigation:* Log the actual attack start and end times from the attacker process. Only count packets within the nominal attack window. If the attack includes a setup phase, report both "full run" BAF and "pulse-only" BAF.
- **Packet fragmentation:** Large DNS responses may be fragmented at the IP layer, complicating byte counting.
  - *Mitigation:* Count all IP packets (fragmented or not) to compute bytes accurately. `tcpdump` and standard packet analysis tools handle fragmentation automatically.

## Output Schema
```csv
timestamp_utc,attack_run_id,attacker_total_bytes,target_total_bytes,attack_duration_s,attacker_avg_bandwidth_kbps,target_peak_bandwidth_mbps,baf_measured,baf_theoretical,pulse_duration_ms,pulse_start_offset_s
2026-04-24T12:00:00Z,1,2500,125000000,10.05,2000.0,197.5,10200,10200,50,5.0
2026-04-24T12:00:15Z,2,2480,120000000,10.02,1950.0,189.3,9800,10200,48,5.1
```

## Required Python Libraries

```
scapy>=2.5.0             # packet parsing from pcap files
struct                   # built-in; for binary data handling
datetime                 # built-in; for timestamps
csv                       # built-in; for output
subprocess               # built-in; for tcpdump invocation
re                       # built-in; for parsing tcpdump output
```

## Visualisation Plan

- **Plot Type:** Scatter plot with theoretical reference line
- **X-Axis:** Attack run (or attack parameters such as target window size)
- **Y-Axis:** Observed BAF
- **Annotations:**
  - Horizontal reference line at theoretical BAF from paper (≈ 10,200x per Table 2 of `dnsbomb_paper.md`)
  - Vertical error bars showing variance if multiple runs are performed
  - Text annotation: `"Practical BAF: [X] (Theoretical: 10,200x, Paper: dnsbomb_paper.md § Table 2)"`
  - Data point labels showing pulse duration and measurement alignment quality

## Acceptance Criteria

- **Pulse detection:** Pulse window must be identified in target capture with duration 40–100 ms (consistent with 50 ms literature value)
- **BAF magnitude:** Measured BAF > 100 (i.e., at least 100:1 amplification), confirming multi-order-of-magnitude effect
- **BAF lower bound:** Measured BAF ≥ 1000 (confirming strong amplification even in lab environment)
- **Attacker-target alignment:** Attack start and end times must be within ±1 second between attacker and target captures (ensuring synchronisation)
- **Packet count consistency:** Total bytes from attacker capture ≥ 90% of expected (based on dnsbomb.py parameters)
- **Capture completeness:** Both attacker and target captures contain at least 1000 packets each
