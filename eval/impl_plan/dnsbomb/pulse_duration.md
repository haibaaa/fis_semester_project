# Implementation Plan: Pulse Duration
**Vulnerability:** dnsbomb
**TOML Spec Reference:** `eval/spec/dnsbomb.toml`
**Metric File Reference:** `eval/evaluations/dnsbomb/pulse_duration.md`

## Data Source
- **Primary:** Target-side packet capture via `tcpdump` on the target container's ingress interface during the DNSBOMB attack
- **Secondary / Validation:** Reflector-side egress capture showing when the reflector emits the concentrated burst
- **Rationale:** The target observes the victim-side burst directly. Measuring its duration in the packet capture provides ground-truth timing of the concentration window.

## Collection Mechanism
- **Method:**
  1. Start `tcpdump` on the target ingress interface: `tcpdump -i eth0 -w /tmp/target_capture.pcap udp port 53`
  2. Launch `dnsbomb.py` on the attacker
  3. Allow attack to complete (~10 seconds)
  4. Stop `tcpdump`
  5. Post-process the capture:
     - Extract all inbound DNS packets (or responses)
     - Group packets into per-millisecond time bins and compute bandwidth per bin
     - Identify the concentration window as the contiguous interval where bandwidth exceeds a threshold (e.g., 100 Mb/s or 10× baseline)
     - Measure the duration of this window in milliseconds
- **Sampling Frequency:** Packet-level capture; aggregate into 1 ms bins for bandwidth time series
- **Collection Script:** `eval/impl/dnsbomb/collect_pulse_duration.py`

## Race Conditions & Timing Risks
- **Threshold sensitivity:** The definition of "pulse onset" and "pulse end" depends on the bandwidth threshold chosen. A threshold that is too low will include low-rate tail traffic; too high will miss the pulse entirely.
  - *Mitigation:* Use a threshold derived from the attacker's average rate (e.g., 50 QPS × avg_response_size / 10s = baseline bandwidth). Pulse threshold should be ≥ 10× baseline. Document the threshold value. If available, also report the observed burst profile (full width at half max, or FWHM) to characterise pulse shape independently of threshold.
- **Pulse fragmentation:** If multiple pulses occur (e.g., if the attacker repeats rounds), the collection script must detect them separately or aggregate them correctly.
  - *Mitigation:* Set a minimum gap threshold (e.g., 100 ms of low-rate traffic) to separate distinct pulses. Report the number of pulses detected.
- **Capture timing precision:** `tcpdump` relies on kernel packet timestamps, which may have limited precision or clock skew on containerized systems.
  - *Mitigation:* Verify timestamp precision (should be microsecond or better). If skew is suspected, use multiple capture sources and correlate. Document the observed precision.
- **Packet loss:** If `tcpdump` drops packets during the high-rate burst, the pulse duration may be fragmented or shortened.
  - *Mitigation:* Increase kernel buffer size (`-B` flag) and enable non-blocking capture. Check `tcpdump` output for drop statistics. If drops occur during the pulse, acknowledge the measurement as a lower bound.

## Output Schema
```csv
timestamp_utc,attack_run_id,pulse_start_time_iso,pulse_end_time_iso,pulse_duration_ms,pulse_start_offset_from_attack_start_s,threshold_bandwidth_mbps,peak_bandwidth_during_pulse_mbps
2026-04-24T12:00:00Z,1,2026-04-24T12:00:05.000Z,2026-04-24T12:00:05.050Z,50,5.0,100,197.5
2026-04-24T12:00:20Z,2,2026-04-24T12:00:25.010Z,2026-04-24T12:00:25.055Z,45,5.0,100,189.3
```

## Required Python Libraries

```
scapy>=2.5.0             # packet parsing
struct                   # built-in; for binary data handling
datetime                 # built-in; for timestamps
csv                       # built-in; for output
subprocess               # built-in; for tcpdump invocation
numpy                    # optional; for time-series analysis (convolution for FWHM)
re                       # built-in; for parsing tcpdump output
```

## Visualisation Plan

- **Plot Type:** Time-series line chart showing target-side inbound bandwidth over 10–15 seconds (full attack window)
- **X-Axis:** Time (seconds) from attack start
- **Y-Axis:** Inbound bandwidth at target (Mb/s)
- **Annotations:**
  - Shaded region marking the detected pulse duration (e.g., 5.0–5.05 seconds)
  - Horizontal threshold line used to define pulse (e.g., 100 Mb/s)
  - Text annotation: `"Pulse duration: [X] ms (Paper: ~50 ms, dnsbomb_paper.md § 6.1)"`
  - Baseline bandwidth outside pulse marked as reference

## Acceptance Criteria

- **Pulse detection:** A contiguous bandwidth spike is detected with clear onset and offset
- **Pulse duration 10–100 ms:** Measured pulse duration is within 10–100 ms (consistent with literature value of ~50 ms)
- **Threshold robustness:** Pulse is detectable across threshold values in the range 50–200 Mb/s (confirming the spike is well-pronounced)
- **Baseline separation:** Baseline bandwidth (outside pulse) is ≤ 20% of pulse peak bandwidth
- **Capture alignment:** Attack start time (from attacker logs) and pulse start time are within ±1 second
- **Temporal consistency:** Multiple runs show pulse durations within ±10 ms of each other (acceptable variance for lab measurement)
