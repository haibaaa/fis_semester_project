#!/usr/bin/env python3
"""
Metric Collection: Accumulation Efficiency (DNSBOMB - CVE-2024-25617)
Measures the query aggregation ratio (PCE) by counting inbound attacker
queries vs outbound upstream queries at the reflector.
Expected PCE: close to the number of queries (e.g., 500:1).
"""

import subprocess
import csv
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    from scapy.all import PcapReader, UDP, DNS, IP
except ImportError:
    print("ERROR: scapy is required. Run with: uv run --with scapy <script>", file=sys.stderr)
    sys.exit(1)

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
OUTPUT_DIR = Path(__file__).parent.parent / "results" / "dnsbomb"
OUTPUT_CSV = OUTPUT_DIR / "accumulation_efficiency.csv"

ATTACKER_CONTAINER = "dnsbomb-attacker"
REFLECTOR_CONTAINER = "dnsbomb-reflector"
PCAP_FILE_CONTAINER = "/tmp/reflector_capture.pcap"
PCAP_FILE_HOST = str(OUTPUT_DIR / "reflector_capture.pcap")

TARGET_IP = "172.30.0.4"
REFLECTOR_IP = "172.30.0.3"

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
        print(f"[accum_eff] Container check failed: {e}", file=sys.stderr)
        return False

def collect():
    print("=" * 70)
    print("PHASE 5: Accumulation Efficiency (DNSBOMB - CVE-2024-25617)")
    print("=" * 70)

    if not check_container_running(ATTACKER_CONTAINER) or not check_container_running(REFLECTOR_CONTAINER):
        print("ERROR: required containers not running", file=sys.stderr)
        return None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []

    # 1. Start tcpdump on reflector (capture both port 53 and port 5353)
    print(f"[accum_eff] Starting tcpdump on {REFLECTOR_CONTAINER}...")
    subprocess.run(["docker", "exec", REFLECTOR_CONTAINER, "rm", "-f", PCAP_FILE_CONTAINER], check=False)
    tcpdump_proc = subprocess.Popen([
        "docker", "exec", REFLECTOR_CONTAINER,
        "tcpdump", "-i", "any", "-w", PCAP_FILE_CONTAINER, "udp port 53 or udp port 5353"
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)

    # 2. Run dnsbomb.py
    print(f"[accum_eff] Launching attack: {QUERIES} queries @ {RATE} QPS...")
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
        print(f"[accum_eff] Attack execution error: {e}", file=sys.stderr)
        subprocess.run(["docker", "exec", REFLECTOR_CONTAINER, "sh", "-c", "kill -2 $(pidof tcpdump)"], check=False)
        return None
    actual_duration = time.time() - t_start
    print(f"[accum_eff] Attack completed in {actual_duration:.2f}s")

    # 3. Stop tcpdump
    time.sleep(1)
    subprocess.run(["docker", "exec", REFLECTOR_CONTAINER, "sh", "-c", "kill -2 $(pidof tcpdump)"], check=False)
    tcpdump_proc.wait(timeout=10)

    # 4. Copy pcap to host
    print(f"[accum_eff] Copying pcap to host...")
    subprocess.run(["docker", "cp", f"{REFLECTOR_CONTAINER}:{PCAP_FILE_CONTAINER}", PCAP_FILE_HOST], check=True)

    # 5. Parse pcap
    print(f"[accum_eff] Parsing pcap...")
    inbound_queries = 0
    outbound_queries = 0

    with PcapReader(PCAP_FILE_HOST) as pcap:
        for pkt in pcap:
            if UDP in pkt and DNS in pkt and pkt[DNS].qr == 0:  # Query
                if IP in pkt:
                    src_ip = pkt[IP].src
                    dst_port = pkt[UDP].dport
                    
                    # Inbound from attacker (spoofed target IP) to port 53
                    if src_ip == TARGET_IP and dst_port == 53:
                        inbound_queries += 1
                    
                    # Outbound to delay nameserver (port 5353)
                    # Note: reflector's Unbound forwards to 127.0.0.1:5353
                    elif dst_port == 5353:
                        outbound_queries += 1

    if outbound_queries == 0:
        pce = float(inbound_queries) if inbound_queries > 0 else 0.0
    else:
        pce = inbound_queries / outbound_queries

    print(f"[accum_eff] Inbound queries from attacker: {inbound_queries}")
    print(f"[accum_eff] Outbound queries to upstream:  {outbound_queries}")
    print(f"[accum_eff] Accumulation Ratio (PCE):      {pce:.1f}x")

    rows.append({
        "timestamp_utc": ts_start,
        "attack_run_id": int(time.time()),
        "inbound_queries_counted": inbound_queries,
        "outbound_queries_counted": outbound_queries,
        "accumulation_ratio_pce": round(pce, 2),
        "aggregation_window_s": round(actual_duration, 2),
        "attack_phase": "full_attack"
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
        print(f"[accum_eff] Written: {OUTPUT_CSV}")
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
