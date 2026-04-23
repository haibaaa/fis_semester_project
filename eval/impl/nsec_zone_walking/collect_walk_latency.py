#!/usr/bin/env python3
"""
Metric Collection: Walk Latency (NSEC Zone Walking)
Measures total wall-clock time required to exhaust the NSEC chain.
"""

import subprocess
import time
import json
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

# Configuration
LAB_DIR = Path(__file__).parent.parent.parent.parent / "zone-walk"
COMPOSE_FILE = LAB_DIR / "docker-compose.yml"
ATTACKER_CONTAINER = "attacker"
OUTPUT_DIR = Path(__file__).parent.parent / "results" / "nsec_zone_walking"
OUTPUT_CSV = OUTPUT_DIR / "walk_latency.csv"

def check_container_running(container_name):
    """Verify container is running via docker inspect."""
    try:
        result = subprocess.run(
            ["docker", "inspect", "--format={{.State.Running}}", container_name],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0 and result.stdout.strip() == "true"
    except Exception as e:
        print(f"Error checking container status: {e}")
        return False

def collect_walk_latency():
    """Execute ldns-zwalk and measure wall-clock time."""
    print("[walk_latency] Starting collection...")
    
    # Verify container health
    if not check_container_running(ATTACKER_CONTAINER):
        print(f"ERROR: Container {ATTACKER_CONTAINER} is not running", file=sys.stderr)
        return None
    
    print(f"[walk_latency] Container {ATTACKER_CONTAINER} is healthy")
    
    # Prepare output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    try:
        # Execute ldns-zwalk with timing
        # ldns-zwalk @nameserver zone
        cmd = ["docker", "exec", ATTACKER_CONTAINER, "ldns-zwalk", "@malicious-ns", "attack.er"]
        
        print(f"[walk_latency] Executing: {' '.join(cmd)}")
        start_time = time.perf_counter()
        start_epoch = datetime.now(timezone.utc)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        end_time = time.perf_counter()
        end_epoch = datetime.now(timezone.utc)
        elapsed = end_time - start_time
        
        # Parse ldns-zwalk output for label count
        labels_recovered = len(result.stdout.strip().split('\n')) if result.stdout.strip() else 0
        
        # Determine status
        walk_status = "success" if result.returncode == 0 else f"error_code_{result.returncode}"
        
        if result.returncode != 0:
            print(f"WARNING: ldns-zwalk exited with code {result.returncode}", file=sys.stderr)
            if result.stderr:
                print(f"stderr: {result.stderr[:200]}", file=sys.stderr)
        
        # Record result
        result_dict = {
            "timestamp_utc": start_epoch.isoformat(),
            "start_time_epoch_s": start_time,
            "end_time_epoch_s": end_time,
            "elapsed_seconds": round(elapsed, 3),
            "labels_recovered": labels_recovered,
            "walk_status": walk_status,
            "stdout_lines": len(result.stdout.strip().split('\n')) if result.stdout.strip() else 0,
            "stderr": result.stderr[:200] if result.stderr else ""
        }
        
        print(f"[walk_latency] Walk completed:")
        print(f"  - Elapsed: {elapsed:.3f}s")
        print(f"  - Labels recovered: {labels_recovered}")
        print(f"  - Status: {walk_status}")
        
        return result_dict
        
    except subprocess.TimeoutExpired:
        print("ERROR: ldns-zwalk timed out after 60 seconds", file=sys.stderr)
        return None
    except Exception as e:
        print(f"ERROR during collection: {e}", file=sys.stderr)
        return None

def write_csv(results):
    """Write results to CSV file."""
    if not results:
        print("ERROR: No results to write", file=sys.stderr)
        return False
    
    try:
        file_exists = OUTPUT_CSV.exists()
        
        with open(OUTPUT_CSV, 'a' if file_exists else 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=results.keys())
            if not file_exists:
                writer.writeheader()
            writer.writerow(results)
        
        print(f"[walk_latency] Results written to {OUTPUT_CSV}")
        return True
    except Exception as e:
        print(f"ERROR writing CSV: {e}", file=sys.stderr)
        return False

def main():
    """Main collection routine."""
    print(f"[walk_latency] Phase 5: Collection started")
    print(f"[walk_latency] Output directory: {OUTPUT_DIR}")
    print(f"[walk_latency] Output CSV: {OUTPUT_CSV}")
    
    result = collect_walk_latency()
    if result is None:
        print("[walk_latency] Collection FAILED", file=sys.stderr)
        return 1
    
    if not write_csv(result):
        print("[walk_latency] CSV write FAILED", file=sys.stderr)
        return 1
    
    print("[walk_latency] Collection SUCCEEDED")
    return 0

if __name__ == "__main__":
    sys.exit(main())
