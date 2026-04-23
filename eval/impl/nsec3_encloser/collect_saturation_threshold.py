#!/usr/bin/env python3
"""
Metric Collection: Saturation Threshold (NSEC3 Encloser - CVE-2023-50868)
Determines the attack QPS at which the resolver CPU reaches 90% utilisation.
Theoretical basis: single-core saturation at ~500 QPS (nsec3_attack_paper.md).

Method: step-ramp attack — run short bursts at increasing QPS levels,
measure resolver CPU at each step, identify the saturation knee.
"""

import subprocess
import csv
import sys
import time
import threading
import json
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
LAB_DIR = PROJECT_ROOT / "nsec3-lab"
OUTPUT_DIR = Path(__file__).parent.parent / "results" / "nsec3_encloser"
OUTPUT_CSV = OUTPUT_DIR / "saturation_threshold.csv"

RESOLVER_CONTAINER = "victim-resolver"
ATTACKER_CONTAINER = "attacker"
# QPS levels to sweep (step-ramp)
QPS_STEPS = [50, 100, 200, 300, 400, 500, 600, 700, 800]
STEP_DURATION_S = 20   # run each QPS level for 20s
SETTLE_S = 5           # pause between steps for CPU to recover
SATURATION_PCT = 90.0  # definition of saturation


def check_container_running(name):
    try:
        r = subprocess.run(
            ["docker", "inspect", "--format={{.State.Running}}", name],
            capture_output=True, text=True, timeout=5
        )
        return r.returncode == 0 and r.stdout.strip() == "true"
    except Exception as e:
        print(f"[saturation] Container check failed: {e}", file=sys.stderr)
        return False


def get_cpu_percent(container):
    """Sample current CPU% from docker stats."""
    try:
        r = subprocess.run(
            ["docker", "stats", "--no-stream", "--format={{json .}}", container],
            capture_output=True, text=True, timeout=5
        )
        if r.returncode == 0:
            data = json.loads(r.stdout.strip())
            return float(data.get("CPUPerc", "0%").rstrip("%"))
    except Exception:
        pass
    return 0.0


def collect_cpu_during(container, duration_s, interval_s=2.0):
    """Poll CPU at interval_s Hz for duration_s. Returns list of readings."""
    readings = []
    t_end = time.time() + duration_s
    while time.time() < t_end:
        readings.append(get_cpu_percent(container))
        time.sleep(interval_s)
    return readings


def run_attack_at_qps(qps, duration_s):
    """Launch attack at specified QPS and wait for completion."""
    try:
        r = subprocess.run(
            ["docker", "compose", "-f", str(LAB_DIR / "docker-compose.yml"),
             "exec", "-T", ATTACKER_CONTAINER,
             "python3", "/attack/attack.py",
             "--rate", str(qps),
             "--duration", str(duration_s)],
            capture_output=True, text=True,
            timeout=duration_s + 30
        )
        return r.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    except Exception as e:
        print(f"[saturation] Attack error at {qps} QPS: {e}", file=sys.stderr)
        return False


def collect():
    print("=" * 70)
    print("PHASE 5: Saturation Threshold (NSEC3 Encloser - CVE-2023-50868)")
    print("=" * 70)

    if not check_container_running(RESOLVER_CONTAINER):
        print(f"ERROR: {RESOLVER_CONTAINER} not running", file=sys.stderr)
        return None
    if not check_container_running(ATTACKER_CONTAINER):
        print(f"ERROR: {ATTACKER_CONTAINER} not running", file=sys.stderr)
        return None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    saturation_qps = None

    for qps in QPS_STEPS:
        print(f"[saturation] === Step: {qps} QPS ({STEP_DURATION_S}s) ===")
        ts_start = datetime.now(timezone.utc).isoformat()

        # Run attack + collect CPU concurrently
        cpu_readings = []
        attack_thread = threading.Thread(
            target=run_attack_at_qps, args=(qps, STEP_DURATION_S), daemon=True
        )
        attack_thread.start()
        cpu_readings = collect_cpu_during(RESOLVER_CONTAINER, STEP_DURATION_S, interval_s=2.0)
        attack_thread.join(timeout=STEP_DURATION_S + 10)

        mean_cpu = sum(cpu_readings) / len(cpu_readings) if cpu_readings else 0.0
        max_cpu  = max(cpu_readings) if cpu_readings else 0.0
        is_saturated = max_cpu >= SATURATION_PCT

        print(f"[saturation]   Mean CPU: {mean_cpu:.1f}%  Max CPU: {max_cpu:.1f}%  Saturated: {is_saturated}")

        rows.append({
            "timestamp_utc": ts_start,
            "attack_qps": qps,
            "step_duration_s": STEP_DURATION_S,
            "mean_cpu_percent": round(mean_cpu, 2),
            "max_cpu_percent": round(max_cpu, 2),
            "saturated": 1 if is_saturated else 0,
            "num_cpu_samples": len(cpu_readings),
        })

        if is_saturated and saturation_qps is None:
            saturation_qps = qps
            print(f"[saturation] >>> SATURATION THRESHOLD DETECTED at {qps} QPS <<<")

        # Settle
        print(f"[saturation]   Settling ({SETTLE_S}s)...")
        time.sleep(SETTLE_S)

    if saturation_qps:
        print(f"[saturation] Final: Saturation threshold = {saturation_qps} QPS (theoretical: 500 QPS)")
    else:
        print(f"[saturation] WARNING: CPU did not reach {SATURATION_PCT}% at any tested QPS level")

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
        print(f"[saturation] Written: {OUTPUT_CSV} ({len(rows)} rows)")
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
