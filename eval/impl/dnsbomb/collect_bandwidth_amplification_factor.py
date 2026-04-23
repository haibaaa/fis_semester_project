#!/usr/bin/env python3
"""
Metric Collection: Bandwidth Amplification Factor (DNSBOMB - CVE-2024-25617)
Measures the BAF by comparing target peak bandwidth to attacker average bandwidth.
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
    print("ERROR: scapy is required.", file=sys.stderr)
    sys.exit(1)

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
OUTPUT_DIR = Path(__file__).parent.parent / "results" / "dnsbomb"
OUTPUT_CSV = OUTPUT_DIR / "bandwidth_amplification_factor.csv"

ATTACKER_CONTAINER = "dnsbomb-attacker"
TARGET_CONTAINER = "dnsbomb-target"

PCAP_ATTACKER_CONTAINER = "/tmp/baf_attacker.pcap"
PCAP_TARGET_CONTAINER = "/tmp/baf_target.pcap"
PCAP_ATTACKER_HOST = str(OUTPUT_DIR / "baf_attacker.pcap")
PCAP_TARGET_HOST = str(OUTPUT_DIR / "baf_target.pcap")

QUERIES = 500
RATE = 50
ROUNDS = 1
BIN_SIZE_MS = 10

def collect():
    print("=" * 70)
    print("PHASE 5: Bandwidth Amplification Factor (DNSBOMB)")
    print("=" * 70)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Start tcpdump
    subprocess.run(["docker", "exec", TARGET_CONTAINER, "rm", "-f", PCAP_TARGET_CONTAINER], check=False)
    subprocess.run(["docker", "exec", ATTACKER_CONTAINER, "rm", "-f", PCAP_ATTACKER_CONTAINER], check=False)
    
    tcp_t = subprocess.Popen(["docker", "exec", TARGET_CONTAINER, "tcpdump", "-i", "eth0", "-w", PCAP_TARGET_CONTAINER, "udp port 53"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tcp_a = subprocess.Popen(["docker", "exec", ATTACKER_CONTAINER, "tcpdump", "-i", "eth0", "-w", PCAP_ATTACKER_CONTAINER, "udp port 53"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)

    # 2. Run dnsbomb.py
    print(f"[baf] Launching attack...")
    ts_start = datetime.now(timezone.utc).isoformat()
    t_start = time.time()
    try:
        subprocess.run([
            "docker", "exec", ATTACKER_CONTAINER, "python3", "/usr/local/bin/dnsbomb.py",
            "--queries", str(QUERIES), "--rate", str(RATE), "--rounds", str(ROUNDS)
        ], check=True, timeout=60)
    except Exception as e:
        print(f"[baf] Attack execution error: {e}", file=sys.stderr)
        return None
    
    actual_duration = time.time() - t_start
    print(f"[baf] Attack completed in {actual_duration:.2f}s")

    # 3. Stop tcpdump
    time.sleep(1)
    subprocess.run(["docker", "exec", TARGET_CONTAINER, "sh", "-c", "kill -2 $(pidof tcpdump)"], check=False)
    subprocess.run(["docker", "exec", ATTACKER_CONTAINER, "sh", "-c", "kill -2 $(pidof tcpdump)"], check=False)
    tcp_t.wait(timeout=10)
    tcp_a.wait(timeout=10)

    # 4. Copy pcaps
    print(f"[baf] Copying pcaps to host...")
    subprocess.run(["docker", "cp", f"{TARGET_CONTAINER}:{PCAP_TARGET_CONTAINER}", PCAP_TARGET_HOST], check=True)
    subprocess.run(["docker", "cp", f"{ATTACKER_CONTAINER}:{PCAP_ATTACKER_CONTAINER}", PCAP_ATTACKER_HOST], check=True)

    # 5. Parse
    print(f"[baf] Parsing pcaps...")
    attacker_bytes = 0
    with PcapReader(PCAP_ATTACKER_HOST) as pcap:
        for pkt in pcap:
            if UDP in pkt: attacker_bytes += len(pkt)
    
    attacker_bw_kbps = (attacker_bytes / actual_duration) * 8 / 1000

    target_bins = defaultdict(int)
    target_bytes = 0
    with PcapReader(PCAP_TARGET_HOST) as pcap:
        for pkt in pcap:
            if UDP in pkt:
                t = float(pkt.time)
                bin_idx = int(t * 1000 // BIN_SIZE_MS)
                target_bins[bin_idx] += len(pkt)
                target_bytes += len(pkt)

    peak_bytes_in_bin = max(target_bins.values()) if target_bins else 0
    target_peak_mbps = (peak_bytes_in_bin * 8) / (BIN_SIZE_MS / 1000.0) / 1_000_000

    if attacker_bw_kbps > 0:
        baf_measured = (target_peak_mbps * 1000) / attacker_bw_kbps
    else:
        baf_measured = 0

    print(f"[baf] Attacker Bandwidth: {attacker_bw_kbps:.2f} Kbps")
    print(f"[baf] Target Peak Bandwidth: {target_peak_mbps:.2f} Mbps")
    print(f"[baf] Bandwidth Amplification Factor: {baf_measured:.1f}x")

    rows.append({
        "timestamp_utc": ts_start,
        "attack_run_id": int(time.time()),
        "attacker_total_bytes": attacker_bytes,
        "target_total_bytes": target_bytes,
        "attack_duration_s": round(actual_duration, 2),
        "attacker_avg_bandwidth_kbps": round(attacker_bw_kbps, 2),
        "target_peak_bandwidth_mbps": round(target_peak_mbps, 2),
        "baf_measured": round(baf_measured, 1),
        "baf_theoretical": 10200,
        "pulse_duration_ms": BIN_SIZE_MS,
        "pulse_start_offset_s": round(actual_duration, 2)
    })
    return rows

def write_csv(rows):
    if not rows: return False
    file_exists = OUTPUT_CSV.exists()
    with open(OUTPUT_CSV, "a" if file_exists else "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        if not file_exists: writer.writeheader()
        writer.writerows(rows)
    return True

if __name__ == "__main__":
    data = collect()
    sys.exit(0 if data and write_csv(data) else 1)
