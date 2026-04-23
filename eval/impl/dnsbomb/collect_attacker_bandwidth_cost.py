#!/usr/bin/env python3
"""
Metric Collection: Attacker Bandwidth Cost (DNSBOMB - CVE-2024-25617)
Measures the actual bandwidth consumed by the attacker during the attack window.
Expected: < 100 Kb/s.
"""

import subprocess
import csv
import sys
import time
import json
from datetime import datetime, timezone
from pathlib import Path

try:
    from scapy.all import PcapReader, UDP, DNS
except ImportError:
    print("ERROR: scapy is required. Run with: uv run --with scapy <script>", file=sys.stderr)
    sys.exit(1)

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
LAB_DIR = PROJECT_ROOT / "dnsbomb" / "dnsbomb-lab"
OUTPUT_DIR = Path(__file__).parent.parent / "results" / "dnsbomb"
OUTPUT_CSV = OUTPUT_DIR / "attacker_bandwidth_cost.csv"

ATTACKER_CONTAINER = "dnsbomb-attacker"
PCAP_FILE_CONTAINER = "/tmp/attacker_capture.pcap"
PCAP_FILE_HOST = str(OUTPUT_DIR / "attacker_capture.pcap")

# Attack parameters
QUERIES = 500
RATE = 50
ROUNDS = 1
ATTACK_DURATION = (QUERIES / RATE) + 2  # ~12 seconds

def check_container_running(name):
    try:
        r = subprocess.run(
            ["docker", "inspect", "--format={{.State.Running}}", name],
            capture_output=True, text=True, timeout=5
        )
        return r.returncode == 0 and r.stdout.strip() == "true"
    except Exception as e:
        print(f"[attacker_bw] Container check failed: {e}", file=sys.stderr)
        return False

def collect():
    print("=" * 70)
    print("PHASE 5: Attacker Bandwidth Cost (DNSBOMB - CVE-2024-25617)")
    print("=" * 70)

    if not check_container_running(ATTACKER_CONTAINER):
        print(f"ERROR: {ATTACKER_CONTAINER} not running", file=sys.stderr)
        return None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Start tcpdump on attacker
    print(f"[attacker_bw] Starting tcpdump on {ATTACKER_CONTAINER}...")
    subprocess.run(["docker", "exec", ATTACKER_CONTAINER, "rm", "-f", PCAP_FILE_CONTAINER], check=False)
    tcpdump_proc = subprocess.Popen([
        "docker", "exec", ATTACKER_CONTAINER,
        "tcpdump", "-i", "eth0", "-w", PCAP_FILE_CONTAINER, "udp port 53"
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)  # Give tcpdump time to initialize

    # 2. Run dnsbomb.py
    print(f"[attacker_bw] Launching attack: {QUERIES} queries @ {RATE} QPS...")
    ts_start = datetime.now(timezone.utc).isoformat()
    t_start = time.time()
    try:
        subprocess.run([
            "docker", "exec", ATTACKER_CONTAINER,
            "python3", "/usr/local/bin/dnsbomb.py",
            "--queries", str(QUERIES),
            "--rate", str(RATE),
            "--rounds", str(ROUNDS)
        ], check=True, timeout=60)
    except Exception as e:
        print(f"[attacker_bw] Attack execution error: {e}", file=sys.stderr)
        tcpdump_proc.terminate()
        return None
    t_end = time.time()
    actual_duration = t_end - t_start
    print(f"[attacker_bw] Attack completed in {actual_duration:.2f}s")

    # 3. Stop tcpdump
    time.sleep(1) # Ensure last packets are written
    subprocess.run(["docker", "exec", ATTACKER_CONTAINER, "sh", "-c", "kill -2 $(pidof tcpdump)"], check=False)
    tcpdump_proc.wait(timeout=10)

    # 4. Copy pcap to host
    print(f"[attacker_bw] Copying pcap to host...")
    subprocess.run(["docker", "cp", f"{ATTACKER_CONTAINER}:{PCAP_FILE_CONTAINER}", PCAP_FILE_HOST], check=True)

    # 5. Parse pcap
    print(f"[attacker_bw] Parsing pcap...")
    total_bytes = 0
    packet_count = 0
    with PcapReader(PCAP_FILE_HOST) as pcap:
        for pkt in pcap:
            if UDP in pkt and pkt[UDP].dport == 53:
                total_bytes += len(pkt)
                packet_count += 1

    if packet_count == 0:
        print("[attacker_bw] WARNING: No packets captured. Ensure tcpdump works inside container.")
        return None

    avg_bw_kbps = (total_bytes / actual_duration) * 8 / 1000

    print(f"[attacker_bw] Captured: {packet_count} packets, {total_bytes} bytes")
    print(f"[attacker_bw] Average attacker bandwidth: {avg_bw_kbps:.2f} Kb/s")

    rows.append({
        "timestamp_utc": ts_start,
        "attack_run_id": int(time.time()),
        "total_bytes_captured": total_bytes,
        "attack_duration_seconds": round(actual_duration, 2),
        "avg_bandwidth_kbps": round(avg_bw_kbps, 2),
        "bandwidth_time_series_json": "{}" # Simplified for now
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
        print(f"[attacker_bw] Written: {OUTPUT_CSV}")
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
