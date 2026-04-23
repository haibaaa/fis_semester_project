#!/usr/bin/env python3
"""
Metric Collection: CPU Spike (NSEC3 Encloser - CVE-2023-50868)
Measures resolver CPU utilisation during the attack.
"""

import subprocess
import json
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
OUTPUT_CSV = OUTPUT_DIR / "cpu_spike.csv"

RESOLVER_CONTAINER = "victim-resolver"
ATTACKER_CONTAINER = "attacker"
ATTACK_RATE_QPS = 500
ATTACK_DURATION_S = 60
BASELINE_DURATION_S = 10
POSTATTACK_BUFFER_S = 0

def check_container_running(container_name):
    """Verify container is running."""
    try:
        result = subprocess.run(
            ["docker", "inspect", "--format={{.State.Running}}", container_name],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0 and result.stdout.strip() == "true"
    except Exception as e:
        print(f"Error checking container status: {e}", file=sys.stderr)
        return False

def collect_docker_stats(container_name, duration_s, description=""):
    """Collect docker stats at 1 Hz sampling frequency."""
    print(f"[cpu_spike] Collecting stats for {container_name}: {description}")
    
    stats_data = []
    start_time = time.time()
    start_epoch = datetime.now(timezone.utc)
    
    cmd = ["docker", "stats", "--no-stream", "--format={{json .}}", container_name]
    
    try:
        # Poll docker stats at ~1 Hz for the specified duration
        while True:
            elapsed = time.time() - start_time
            if elapsed > duration_s:
                break
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3
            )
            
            if result.returncode == 0:
                try:
                    data = json.loads(result.stdout.strip())
                    
                    # Extract CPU percentage
                    cpu_percent = float(data.get("CPUPerc", "0%").rstrip('%'))
                    # Parse memory: handles kB, MiB, GiB, MB, GB units from docker stats
                    def parse_mem_mb(mem_str):
                        try:
                            mem_str = mem_str.split()[0].strip()
                            if mem_str.endswith('GiB'):
                                return float(mem_str[:-3]) * 1024
                            elif mem_str.endswith('MiB'):
                                return float(mem_str[:-3])
                            elif mem_str.endswith('kB'):
                                return float(mem_str[:-2]) / 1024
                            elif mem_str.endswith('GB'):
                                return float(mem_str[:-2]) * 1024
                            elif mem_str.endswith('MB'):
                                return float(mem_str[:-2])
                            elif mem_str.endswith('B'):
                                return float(mem_str[:-1]) / (1024*1024)
                            else:
                                return float(mem_str) / (1024*1024)
                        except Exception:
                            return 0.0
                    raw_mem = data.get("MemUsage", "0B")
                    memory_mb = parse_mem_mb(raw_mem)
                    
                    stat_record = {
                        "elapsed_seconds": round(elapsed, 2),
                        "timestamp_relative": start_epoch.isoformat(),
                        "cpu_percent": cpu_percent,
                        "memory_mb": memory_mb,
                        "description": description
                    }
                    
                    stats_data.append(stat_record)
                    
                except (json.JSONDecodeError, ValueError) as e:
                    print(f"[cpu_spike] Error parsing stats: {e}", file=sys.stderr)
            
            time.sleep(1)
    
    except KeyboardInterrupt:
        print("[cpu_spike] Collection interrupted")
    except Exception as e:
        print(f"[cpu_spike] Error during collection: {e}", file=sys.stderr)
    
    return stats_data

def run_attack():
    """Execute the NSEC3 encloser attack in background."""
    print(f"[cpu_spike] Launching attack ({ATTACK_RATE_QPS} QPS for {ATTACK_DURATION_S}s)...")
    
    try:
        # attack.py lives in /attack/ (the WORKDIR set in the attacker Dockerfile)
        cmd = [
            "docker", "compose", "-f", str(LAB_DIR / "docker-compose.yml"),
            "exec", "-T", ATTACKER_CONTAINER,
            "python3", "/attack/attack.py",
            "--rate", str(ATTACK_RATE_QPS),
            "--duration", str(ATTACK_DURATION_S)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=ATTACK_DURATION_S + 30
        )
        
        print(f"[cpu_spike] Attack completed (exit code: {result.returncode})")
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print("[cpu_spike] Attack timed out", file=sys.stderr)
        return False
    except Exception as e:
        print(f"[cpu_spike] Error launching attack: {e}", file=sys.stderr)
        return False

def collect_cpu_spike():
    """Main CPU spike collection orchestration."""
    print("[cpu_spike] Starting CPU spike collection...")
    
    # Verify containers
    if not check_container_running(RESOLVER_CONTAINER):
        print(f"ERROR: Container {RESOLVER_CONTAINER} is not running", file=sys.stderr)
        return None
    
    if not check_container_running(ATTACKER_CONTAINER):
        print(f"ERROR: Container {ATTACKER_CONTAINER} is not running", file=sys.stderr)
        return None
    
    print("[cpu_spike] Containers are healthy")
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    all_stats = []
    
    try:
        # Baseline collection (pre-attack)
        print(f"[cpu_spike] ========== BASELINE ({BASELINE_DURATION_S}s) ==========")
        baseline_stats = collect_docker_stats(RESOLVER_CONTAINER, BASELINE_DURATION_S, "baseline")
        all_stats.extend(baseline_stats)
        
        # Attack collection (concurrent with attack)
        print(f"[cpu_spike] ========== ATTACK ({ATTACK_DURATION_S}s) ==========")
        attack_thread = threading.Thread(target=run_attack)
        attack_thread.start()
        
        attack_stats = collect_docker_stats(RESOLVER_CONTAINER, ATTACK_DURATION_S, "attack_active")
        all_stats.extend(attack_stats)
        
        attack_thread.join(timeout=120)
        
        # Post-attack collection
        if POSTATTACK_BUFFER_S > 0:
            print(f"[cpu_spike] ========== POST-ATTACK BUFFER ({POSTATTACK_BUFFER_S}s) ==========")
            postattack_stats = collect_docker_stats(RESOLVER_CONTAINER, POSTATTACK_BUFFER_S, "post_attack")
            all_stats.extend(postattack_stats)
        
        # Compute summary statistics
        if all_stats:
            baseline_cpu = [s["cpu_percent"] for s in all_stats if s["description"] == "baseline"]
            attack_cpu = [s["cpu_percent"] for s in all_stats if s["description"] == "attack_active"]
            
            mean_baseline = sum(baseline_cpu) / len(baseline_cpu) if baseline_cpu else 0
            mean_attack = sum(attack_cpu) / len(attack_cpu) if attack_cpu else 0
            max_attack = max(attack_cpu) if attack_cpu else 0
            
            print(f"[cpu_spike] Summary:")
            print(f"  - Baseline CPU: {mean_baseline:.1f}% (mean)")
            print(f"  - Attack CPU: {mean_attack:.1f}% (mean), {max_attack:.1f}% (peak)")
            print(f"  - CPU amplification: {max_attack/max(mean_baseline, 1):.1f}x")
            
            return all_stats
        else:
            print("ERROR: No statistics collected", file=sys.stderr)
            return None
        
    except Exception as e:
        print(f"ERROR during collection: {e}", file=sys.stderr)
        return None

def write_csv(stats):
    """Write stats to CSV file."""
    if not stats:
        print("ERROR: No stats to write", file=sys.stderr)
        return False
    
    try:
        file_exists = OUTPUT_CSV.exists()
        
        with open(OUTPUT_CSV, 'a' if file_exists else 'w', newline='') as f:
            fieldnames = stats[0].keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not file_exists:
                writer.writeheader()
            writer.writerows(stats)
        
        print(f"[cpu_spike] Results written to {OUTPUT_CSV} ({len(stats)} rows)")
        return True
    except Exception as e:
        print(f"ERROR writing CSV: {e}", file=sys.stderr)
        return False

def main():
    """Main collection routine."""
    print("=" * 70)
    print("PHASE 5: CPU Spike Collection (NSEC3 Encloser - CVE-2023-50868)")
    print("=" * 70)
    
    stats = collect_cpu_spike()
    if stats is None:
        print("[cpu_spike] Collection FAILED", file=sys.stderr)
        return 1
    
    if not write_csv(stats):
        print("[cpu_spike] CSV write FAILED", file=sys.stderr)
        return 1
    
    print("[cpu_spike] Collection SUCCEEDED")
    return 0

if __name__ == "__main__":
    sys.exit(main())
