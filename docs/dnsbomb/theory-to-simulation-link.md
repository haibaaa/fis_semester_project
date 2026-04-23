# Theory to Simulation Link: DNSBOMB (CVE-2024-25617)

## Variable Mapping
The mathematical metrics defined in `/papers/dnsbomb_paper.md` are directly translated into the configuration files and scripts of the `dnsbomb-lab`:

- **Accumulation Window ($TA$):** Mapped to the `resolver-query-timeout: 10000` (10 seconds) setting in `reflector/unbound.conf`.
- **Response Holding ($HOLD\_SECONDS$):** Implemented in `reflector/nameserver_delay.py` as `8.5s`. This ensures the response arrives just before the $TA$ expires, triggering the concentration phase.
- **Packet Size Amplification ($SV$):** Controlled by `reflector/unbound.conf` (`edns-buffer-size: 4096`) and `nameserver_delay.py` (`TARGET_RESPONSE_BYTES = 4096`), maximizing the $SCE$ factor.
- **Query Count ($PA$):** Tunable in `attacker/dnsbomb.py` via the `--queries` flag, allowing us to test different pulse magnitudes.

## Scaling Argument
The simulation demonstrates how a negligible attacker-side bandwidth of **~19 Kb/s** can generate a pulse of **~196 Mb/s** at the target. This 10,000x amplification scales devastatingly in real-world environments:
- As documented in the paper, real-world tests reached **2.9 Gb/s** peak pulse magnitude using a single Unbound resolver.
- By coordinating multiple resolvers (as proposed in the "Extensions" section of the paper and our own documentation), an attacker can easily saturate a 10Gb/s or even 40Gb/s backbone link with very few resources.

## Parameter Choice: Why 4,096-byte EDNS0?
The choice of a 4,096-byte EDNS0 buffer is a deliberate methodological decision to validate the **Vulnerability to DNS Flag Day 2020 violations**. 
- Modern DNS best practices (Flag Day 2020) recommend limiting UDP payloads to 1,232 bytes to avoid fragmentation issues. 
- By using the 4,096-byte default found in Unbound 1.19.0, we demonstrate that resolvers prioritizing performance/throughput over strict Flag Day compliance are 4x more effective as DNSBOMB reflectors.
