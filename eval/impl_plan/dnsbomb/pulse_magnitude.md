# Implementation Plan: Pulse Magnitude
**Vulnerability:** dnsbomb
**TOML Spec Reference:** `eval/spec/dnsbomb.toml`
**Metric File Reference:** `eval/evaluations/dnsbomb/pulse_magnitude.md`

## Data Source
- **Primary:** Target-side packet capture via `tcpdump` on the target container's ingress interface, post-processed to extract peak inbound bandwidth during the concentration phase
- **Secondary / Validation:** Reflector-side egress capture correlating outbound response burst timing and byte count
- **Rationale:** The target observes the peak ingress bandwidth directly. This provides ground truth for the magnitude of the victim-side burst without relying on reflector instrumentation.

## Collection Mechanism
- **Method:**
  1. Start `tcpdump` on the target ingress interface: `tcpdump -i eth0 -w /tmp/target_capture.pcap udp port 53`
  2. Launch `dnsbomb.py` on the attacker
  3. Allow attack to complete (~10 seconds)
  4. Stop `tcpdump`
  5. Post-process the capture:
     - Extract all inbound packets
     - Aggregate bytes into small time bins (e.g., 10 ms bins) to compute instantaneous bandwidth
     - Identify the pulse window (see `pulse_duration.md` for detection method)
     - Report the peak bandwidth observed during the pulse window
- **Sampling Frequency:** Packet-level capture; aggregate into 10 ms bins for bandwidth time series (allowing sub-pulse temporal resolution)
- **Collection Script:** `eval/impl/dnsbomb/collect_pulse_magnitude.py`

## Race Conditions & Timing Risks
- **Bin size sensitivity:** Coarse time binning (e.g., 1-second bins) will smear the short burst and understate peak bandwidth. Fine binning is required.
  - *Mitigation:* Use 10 ms bins as a starting point. If pulse duration is well-known (~50 ms), ensure bin size is ≤ pulse_duration / 5 to capture peak accurately.
- **Capture alignment:** If the target's `tcpdump` capture does not include the full pulse window due to start/stop timing, peak bandwidth will be understated.
  - *Mitigation:* Start `tcpdump` at least 1 second before attack launch. Stop at least 1 second after attack end. Verify that the capture contains the expected attack window.
- **Packet loss during peak:** High-rate traffic may cause packet loss in the kernel buffer or in `tcpdump` processing, reducing observed peak.
  - *Mitigation:* Increase kernel buffer size (`-B 10000` for 10 MB). Monitor `tcpdump` drop statistics. If drops are detected during the pulse, note them and acknowledge peak as a lower bound.
- **Jumbo packets:** If DNS responses are unusually large (e.g., containing many AAAA records), byte-per-packet rates can vary significantly.
  - *Mitigation:* Log the distribution of packet sizes during the pulse. Verify that average packet size is consistent with DNS response sizes (~500–1500 bytes). If outliers exist, document them separately.

## Output Schema
```csv
timestamp_utc,attack_run_id,pulse_start_s,pulse_end_s,pulse_duration_ms,peak_bandwidth_mbps,peak_bandwidth_gbps,peak_bin_size_ms,mean_bandwidth_during_pulse_mbps,baseline_bandwidth_mbps
2026-04-24T12:00:00Z,1,5.0,5.05,50,197.5,0.1975,10,150.0,3.5
2026-04-24T12:00:20Z,2,5.01,5.056,56,189.3,0.1893,10,145.0,3.2
```

## Required Python Libraries

```
scapy>=2.5.0             # packet parsing and size extraction
struct                   # built-in; for binary data handling
datetime                 # built-in; for timestamps
csv                       # built-in; for output
subprocess               # built-in; for tcpdump invocation
numpy                    # optional; for efficient bin aggregation
re                       # built-in; for parsing tcpdump output
```

## Visualisation Plan

- **Plot Type:** Time-series line chart showing target-side inbound bandwidth over 10–15 seconds, with peak annotated
- **X-Axis:** Time (seconds) from attack start
- **Y-Axis:** Inbound bandwidth at target (Mb/s)
- **Annotations:**
  - Shaded region marking the pulse window
  - Horizontal line at peak bandwidth value
  - Text annotation: `"Peak magnitude: [X] Mb/s (Paper: ~2.9 Gb/s at Internet scale, ~197 Mb/s in isolated lab, dnsbomb_paper.md)"`
  - Baseline bandwidth as a secondary reference line
  - Note: "Lab topology is resource-bounded; absolute magnitude lower than published Internet-scale experiments"

## Acceptance Criteria

- **Peak detection:** Peak bandwidth during pulse ≥ 50 Mb/s (confirming material amplification effect even in lab environment)
- **Peak timing alignment:** Peak occurs within the detected pulse window (consistency check)
- **Baseline separation:** Peak bandwidth is ≥ 10× baseline bandwidth outside pulse
- **Stability across runs:** Multiple runs show peak magnitudes within ±20% of mean (acceptable variance for lab measurement)
- **Capture completeness:** Target capture contains at least 1 second before pulse and 1 second after pulse (to establish baseline)
- **Scaling consistency:** If attack parameters are varied (e.g., attack_qps in TOML), peak magnitude should scale monotonically with query rate
