#!/usr/bin/env python3
"""
Metric Collection: Legitimate Query Loss (NSEC3 Encloser - CVE-2023-50868)
Measures the percentage of benign queries dropped while the attack is active.
Theoretical expectation: 2.7-30% query loss (nsec3_attack_paper.md).
"""

import subprocess
import csv
import sys
import time
import threading
from datetime import datetime, timezone
from pathlib import Path

# Configuration
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
LAB_DIR = PROJECT_ROOT / "nsec3-lab"
OUTPUT_DIR = Path(__file__).parent.parent / "results" / "nsec3_encloser"
OUTPUT_CSV = OUTPUT_DIR / "legitimate_query_loss.csv"

RESOLVER_CONTAINER = "victim-resolver"
ATTACKER_CONTAINER = "attacker"
ATTACK_RATE_QPS = 500
ATTACK_DURATION_S = 60
BASELINE_DURATION_S = 10
PROBE_INTERVAL_S = 1.0       # send 1 legit query per second
PROBE_QUERY = "google.com"   # benign query target
PROBE_TIMEOUT_S = 3.0        # consider failed if no response in 3s


def check_container_running(name):
    try:
        r = subprocess.run(
            ["docker", "inspect", "--format={{.State.Running}}", name],
            capture_output=True, text=True, timeout=5
        )
        return r.returncode == 0 and r.stdout.strip() == "true"
    except Exception as e:
        print(f"[query_loss] Container check failed: {e}", file=sys.stderr)
        return False


def send_probe(resolver_ip="172.20.0.3"):
    """Send a single probe query to the resolver and return (success, latency_ms)."""
    start = time.time()
    try:
        r = subprocess.run(
            ["docker", "exec", RESOLVER_CONTAINER,
             "dig", "+time=3", "+tries=1", f"@{resolver_ip}",
             PROBE_QUERY, "A"],
            capture_output=True, text=True, timeout=PROBE_TIMEOUT_S + 1
        )
        latency_ms = (time.time() - start) * 1000
        success = r.returncode == 0 and "ANSWER SECTION" in r.stdout
        return success, round(latency_ms, 2)
    except subprocess.TimeoutExpired:
        latency_ms = (time.time() - start) * 1000
        return False, round(latency_ms, 2)
    except Exception:
        latency_ms = (time.time() - start) * 1000
        return False, round(latency_ms, 2)


def probe_loop(duration_s, phase_label, results_list):
    """Probe the resolver at ~1 Hz for duration_s seconds, recording results."""
    t_end = time.time() + duration_s
    while time.time() < t_end:
        ts = datetime.now(timezone.utc).isoformat()
        success, latency_ms = send_probe()
        results_list.append({
            "timestamp_utc": ts,
            "phase": phase_label,
            "success": 1 if success else 0,
            "latency_ms": latency_ms,
        })
        time.sleep(PROBE_INTERVAL_S)


def run_attack():
    """Launch the NSEC3 encloser attack in background."""
    print(f"[query_loss] Launching attack ({ATTACK_RATE_QPS} QPS, {ATTACK_DURATION_S}s)...")
    try:
        r = subprocess.run(
            ["docker", "compose", "-f", str(LAB_DIR / "docker-compose.yml"),
             "exec", "-T", ATTACKER_CONTAINER,
             "python3", "/attack/attack.py",
             "--rate", str(ATTACK_RATE_QPS),
             "--duration", str(ATTACK_DURATION_S)],
            capture_output=True, text=True,
            timeout=ATTACK_DURATION_S + 30
        )
        print(f"[query_loss] Attack finished (exit={r.returncode})")
    except subprocess.TimeoutExpired:
        print("[query_loss] Attack timed out", file=sys.stderr)
    except Exception as e:
        print(f"[query_loss] Attack error: {e}", file=sys.stderr)


def collect():
    print("=" * 70)
    print("PHASE 5: Legitimate Query Loss (NSEC3 Encloser - CVE-2023-50868)")
    print("=" * 70)

    if not check_container_running(RESOLVER_CONTAINER):
        print(f"ERROR: {RESOLVER_CONTAINER} not running", file=sys.stderr)
        return None
    if not check_container_running(ATTACKER_CONTAINER):
        print(f"ERROR: {ATTACKER_CONTAINER} not running", file=sys.stderr)
        return None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    all_results = []

    # Baseline phase
    print(f"[query_loss] === BASELINE ({BASELINE_DURATION_S}s) ===")
    probe_loop(BASELINE_DURATION_S, "baseline", all_results)

    # Attack phase — probes + attack in parallel
    print(f"[query_loss] === ATTACK ({ATTACK_DURATION_S}s) ===")
    attack_thread = threading.Thread(target=run_attack, daemon=True)
    attack_thread.start()
    probe_loop(ATTACK_DURATION_S, "attack_active", all_results)
    attack_thread.join(timeout=90)

    # Summary
    baseline_r = [r for r in all_results if r["phase"] == "baseline"]
    attack_r   = [r for r in all_results if r["phase"] == "attack_active"]

    def loss_rate(rows):
        if not rows: return 0.0
        return (1 - sum(r["success"] for r in rows) / len(rows)) * 100

    bl_loss = loss_rate(baseline_r)
    atk_loss = loss_rate(attack_r)
    print(f"[query_loss] Baseline loss: {bl_loss:.1f}%")
    print(f"[query_loss] Attack-window loss: {atk_loss:.1f}%")
    print(f"[query_loss] Total probes: {len(all_results)}")
    return all_results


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
        print(f"[query_loss] Written: {OUTPUT_CSV} ({len(rows)} rows)")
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
