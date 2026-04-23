#!/usr/bin/env python3
"""
Metric Collection: Hash Computation Cost (NSEC3 Encloser - CVE-2023-50868)
Measures the per-query SHA-1 iteration overhead (µs) imposed on the resolver
by NSEC3 encloser queries with 150 iterations.
Theoretical basis: asymmetric computation model — each encloser query forces
150+ SHA-1 iterations at the resolver vs. 1 at the attacker.
"""

import subprocess
import csv
import sys
import time
import statistics
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
LAB_DIR = PROJECT_ROOT / "nsec3-lab"
OUTPUT_DIR = Path(__file__).parent.parent / "results" / "nsec3_encloser"
OUTPUT_CSV = OUTPUT_DIR / "hash_computation_cost.csv"

RESOLVER_CONTAINER = "victim-resolver"
RESOLVER_IP = "172.20.0.3"
ATTACK_ZONE = "attack.er"
# Number of measurement rounds
BASELINE_PROBES = 20
ATTACK_PROBES = 20


def check_container_running(name):
    try:
        r = subprocess.run(
            ["docker", "inspect", "--format={{.State.Running}}", name],
            capture_output=True, text=True, timeout=5
        )
        return r.returncode == 0 and r.stdout.strip() == "true"
    except Exception as e:
        print(f"[hash_cost] Container check failed: {e}", file=sys.stderr)
        return False


def time_single_query(qname, qtype="A"):
    """Time a single query to the resolver. Returns (success, rtt_ms)."""
    t0 = time.perf_counter()
    try:
        r = subprocess.run(
            ["docker", "exec", RESOLVER_CONTAINER,
             "dig", "+time=5", "+tries=1", "+norecurse",
             f"@{RESOLVER_IP}", qname, qtype],
            capture_output=True, text=True, timeout=6
        )
        rtt_ms = (time.perf_counter() - t0) * 1000
        success = r.returncode == 0
        return success, round(rtt_ms, 3)
    except Exception:
        rtt_ms = (time.perf_counter() - t0) * 1000
        return False, round(rtt_ms, 3)


def collect():
    print("=" * 70)
    print("PHASE 5: Hash Computation Cost (NSEC3 Encloser - CVE-2023-50868)")
    print("=" * 70)

    if not check_container_running(RESOLVER_CONTAINER):
        print(f"ERROR: {RESOLVER_CONTAINER} not running", file=sys.stderr)
        return None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []

    # Baseline: time queries to a known existing name
    print(f"[hash_cost] === BASELINE queries (benign existing name) x{BASELINE_PROBES} ===")
    benign_qname = f"ns1.{ATTACK_ZONE}"
    for i in range(BASELINE_PROBES):
        ts = datetime.now(timezone.utc).isoformat()
        ok, rtt = time_single_query(benign_qname)
        # Estimate per-iteration cost: for a positive response, resolver
        # does ~0 NSEC3 hash iterations (name exists, no NSEC3 proof needed)
        rows.append({
            "timestamp_utc": ts,
            "probe_index": i,
            "phase": "baseline",
            "query_name": benign_qname,
            "query_success": 1 if ok else 0,
            "rtt_ms": rtt,
            "nsec3_iterations": 0,
            # Estimated resolver hash overhead: rtt minus network baseline
            "estimated_hash_overhead_us": 0.0,
        })
        time.sleep(0.1)

    # Attack-style: queries for non-existent names force NSEC3 walks (150 iter)
    print(f"[hash_cost] === ATTACK-style queries (non-existent NSEC3 name) x{ATTACK_PROBES} ===")
    import random, string
    baseline_rtts = [r["rtt_ms"] for r in rows if r["phase"] == "baseline" and r["query_success"]]
    network_baseline_ms = statistics.median(baseline_rtts) if baseline_rtts else 5.0

    for i in range(ATTACK_PROBES):
        ts = datetime.now(timezone.utc).isoformat()
        rand_label = "".join(random.choices(string.ascii_lowercase, k=8))
        qname = f"nonexistent-{rand_label}.{ATTACK_ZONE}"
        ok, rtt = time_single_query(qname)
        # Overhead estimate: delta RTT attributable to NSEC3 hash computation
        # 150 SHA-1 iterations per label, ~3 labels checked per NSEC3 proof
        # overhead = (rtt - network_baseline) mapped to per-iteration cost
        iterations = 150
        hash_overhead_ms = max(0, rtt - network_baseline_ms)
        hash_overhead_us_per_iter = (hash_overhead_ms * 1000) / iterations if iterations else 0
        rows.append({
            "timestamp_utc": ts,
            "probe_index": i,
            "phase": "attack_style",
            "query_name": qname,
            "query_success": 1 if ok else 0,
            "rtt_ms": rtt,
            "nsec3_iterations": iterations,
            "estimated_hash_overhead_us": round(hash_overhead_us_per_iter, 3),
        })
        time.sleep(0.1)

    # Summary
    atk_rows = [r for r in rows if r["phase"] == "attack_style" and r["query_success"]]
    bl_rtt = [r["rtt_ms"] for r in rows if r["phase"] == "baseline" and r["query_success"]]
    atk_rtt = [r["rtt_ms"] for r in atk_rows]
    hash_costs = [r["estimated_hash_overhead_us"] for r in atk_rows]

    print(f"[hash_cost] Baseline RTT: {statistics.mean(bl_rtt):.1f} ms (mean)" if bl_rtt else "[hash_cost] No baseline samples")
    print(f"[hash_cost] Attack RTT:   {statistics.mean(atk_rtt):.1f} ms (mean)" if atk_rtt else "[hash_cost] No attack samples")
    print(f"[hash_cost] Est. hash overhead per iteration: {statistics.mean(hash_costs):.2f} µs (mean)" if hash_costs else "[hash_cost] No hash cost samples")

    return rows


def write_csv(rows):
    if not rows:
        print("ERROR: no data to write", file=sys.stderr)
        return False
    file_exists = OUTPUT_CSV.exists()
    try:
        with open(OUTPUT_CSV, "a" if file_exists else "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            if not file_exists:
                writer.writeheader()
            writer.writerows(rows)
        print(f"[hash_cost] Written: {OUTPUT_CSV} ({len(rows)} rows)")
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
