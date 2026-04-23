#!/usr/bin/env python3
"""
Metric Collection: Pulse Magnitude (DNSBOMB - CVE-2024-25617)
Measures the peak inbound bandwidth at the target during the 
concentration phase.
"""

import subprocess
import csv
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from collections import defaultdict

try:
    from scapy.all import PcapReader, UDP
except ImportError:
    print("ERROR: scapy is required. Run with: uv run --with scapy <script>", file=sys.stderr)
    sys.exit(1)

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
OUTPUT_DIR = Path(__file__).parent.parent / "results" / "dnsbomb"
OUTPUT_CSV = OUTPUT_DIR / "pulse_magnitude.csv"

ATTACKER_CONTAINER = "dnsbomb-attacker"
TARGET_CONTAINER = "dnsbomb-target"
PCAP_FILE_CONTAINER = "/tmp/target_capture.pcap"
PCAP_FILE_HOST = str(OUTPUT_DIR / "target_capture.pcap")

# Attack parameters
QUERIES = 500
RATE = 50
ROUNDS = 1
BIN_SIZE_MS = 10  # 10 ms bins

def check_container_running(name):
    try:
        r = subprocess.run(
            ["docker", "inspect", "--format={{.State.Running}}", name],
            capture_output=True, text=True, timeout=5
        )
        return r.returncode == 0 and r.stdout.strip() == "true"
    except Exception as e:
        print(f"[pulse_mag] Container check failed: {e}", file=sys.stderr)
        return False

def collect():
    print("=" * 70)
    print("PHASE 5: Pulse Magnitude (DNSBOMB - CVE-2024-25617)")
    print("=" * 70)

    if not check_container_running(ATTACKER_CONTAINER) or not check_container_running(TARGET_CONTAINER):
        print("ERROR: required containers not running", file=sys.stderr)
        return None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Start tcpdump on target
    print(f"[pulse_mag] Starting tcpdump on {TARGET_CONTAINER}...")
    subprocess.run(["docker", "exec", TARGET_CONTAINER, "rm", "-f", PCAP_FILE_CONTAINER], check=False)
    tcpdump_proc = subprocess.Popen([
        "docker", "exec", TARGET_CONTAINER,
        "tcpdump", "-i", "eth0", "-w", PCAP_FILE_CONTAINER, "udp port 53"
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)

    # 2. Run dnsbomb.py
    print(f"[pulse_mag] Launching attack: {QUERIES} queries @ {RATE} QPS...")
    ts_start_attack = datetime.now(timezone.utc).isoformat()
    try:
        subprocess.run([
            "docker", "exec", ATTACKER_CONTAINER,
            "python3", "/usr/local/bin/dnsbomb.py",
            "--queries", str(QUERIES),
            "--rate", str(RATE),
            "--rounds", str(ROUNDS)
        ], check=True, timeout=60)
    except Exception as e:
        print(f"[pulse_mag] Attack execution error: {e}", file=sys.stderr)
        subprocess.run(["docker", "exec", TARGET_CONTAINER, "sh", "-c", "kill -2 $(pidof tcpdump)"], check=False)
        return None
    print("[pulse_mag] Attack completed")

    # 3. Stop tcpdump
    time.sleep(1)
    subprocess.run(["docker", "exec", TARGET_CONTAINER, "sh", "-c", "kill -2 $(pidof tcpdump)"], check=False)
    tcpdump_proc.wait(timeout=10)

    # 4. Copy pcap to host
    print(f"[pulse_mag] Copying pcap to host...")
    subprocess.run(["docker", "cp", f"{TARGET_CONTAINER}:{PCAP_FILE_CONTAINER}", PCAP_FILE_HOST], check=True)

    # 5. Parse pcap
    print(f"[pulse_mag] Parsing pcap into {BIN_SIZE_MS}ms bins...")
    bins = defaultdict(int)
    total_bytes = 0

    with PcapReader(PCAP_FILE_HOST) as pcap:
        for pkt in pcap:
            if UDP in pkt and pkt[UDP].dport == 53 or pkt[UDP].sport == 53:
                # Group by bin
                t = float(pkt.time)
                bin_idx = int(t * 1000 // BIN_SIZE_MS)
                pkt_len = len(pkt)
                bins[bin_idx] += pkt_len
                total_bytes += pkt_len

    if not bins:
        print("[pulse_mag] WARNING: No packets captured.")
        return None

    # Compute peak bandwidth
    max_bin = max(bins, key=bins.get)
    peak_bytes_in_bin = bins[max_bin]
    
    # bytes -> bits -> Mbps. bin_size_s = BIN_SIZE_MS / 1000
    bin_duration_s = BIN_SIZE_MS / 1000.0
    peak_mbps = (peak_bytes_in_bin * 8) / bin_duration_s / 1_000_000

    # Compute baseline (average of all non-peak bins)
    non_peak_bytes = [b for idx, b in bins.items() if idx != max_bin]
    if non_peak_bytes:
        avg_non_peak = sum(non_peak_bytes) / len(non_peak_bytes)
        baseline_mbps = (avg_non_peak * 8) / bin_duration_s / 1_000_000
    else:
        baseline_mbps = 0.0

    print(f"[pulse_mag] Peak Bandwidth: {peak_mbps:.2f} Mbps (in a {BIN_SIZE_MS}ms window)")
    print(f"[pulse_mag] Baseline Bandwidth: {baseline_mbps:.2f} Mbps")

    rows.append({
        "timestamp_utc": ts_start_attack,
        "attack_run_id": int(time.time()),
        "pulse_start_s": round((max_bin * BIN_SIZE_MS) / 1000.0, 3), # Approximate absolute timestamp
        "pulse_end_s": round(((max_bin + 1) * BIN_SIZE_MS) / 1000.0, 3),
        "pulse_duration_ms": BIN_SIZE_MS,
        "peak_bandwidth_mbps": round(peak_mbps, 2),
        "peak_bandwidth_gbps": round(peak_mbps / 1000.0, 4),
        "peak_bin_size_ms": BIN_SIZE_MS,
        "mean_bandwidth_during_pulse_mbps": round(peak_mbps, 2),
        "baseline_bandwidth_mbps": round(baseline_mbps, 2)
    })

    return rows

def write_csv(rows):
    if not rows:
        return False
    file_exists = OUTPUT_CSV.exists()
    try:
        with open(OUTPUT_CSV, "a" if file_exists else "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            if not file_exists:
                writer.writeheader()
            writer.writerows(rows)
        print(f"[pulse_mag] Written: {OUTPUT_CSV}")
        return True
    except Exception as e:
        print(f"ERROR writing CSV: {e}", file=sys.stderr)
        return False

def main():
    data = collect()
    if data is None:
        return 1
    return 0 if write_csv(data) else 1

if __name__ == "__main__":
    sys.exit(main())
