#!/usr/bin/env python3
"""
Phase 5 Lab Management: NSEC Zone Walking
Orchestrates lab startup, metric collection, and teardown.
"""

import subprocess
import time
import sys
from pathlib import Path

# Configuration
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
ZONE_WALK_DIR = PROJECT_ROOT / "zone-walk"
ATTACKER_CMD = "ldns-zwalk"
MALICIOUS_NS_CONTAINER = "malicious-ns"
ATTACKER_CONTAINER = "attacker"

def run_cmd(cmd, description, timeout=60):
    """Execute command and return result."""
    print(f"[lab] {description}")
    print(f"      CMD: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False if isinstance(cmd, list) else True
        )
        if result.returncode != 0:
            print(f"      WARNING: Exit code {result.returncode}")
            if result.stderr:
                print(f"      stderr: {result.stderr[:200]}")
        return result
    except subprocess.TimeoutExpired:
        print(f"      ERROR: Timed out after {timeout}s")
        return None
    except Exception as e:
        print(f"      ERROR: {e}")
        return None

def lab_startup():
    """Bring up the zone-walk lab."""
    print("[lab] ========== ZONE WALK LAB STARTUP ==========")
    
    # Navigate to zone-walk directory and bring up
    cmd = ["docker", "compose", "-f", str(ZONE_WALK_DIR / "docker-compose.yml"), 
           "up", "-d", "--build"]
    
    result = run_cmd(cmd, "Building and starting zone-walk lab...", timeout=300)
    
    if result is None or result.returncode != 0:
        print("[lab] STARTUP FAILED - will attempt to continue")
        return False
    
    # Wait for services to be healthy
    print("[lab] Waiting for services to be healthy...")
    for i in range(30):
        result = run_cmd(
            ["docker", "compose", "-f", str(ZONE_WALK_DIR / "docker-compose.yml"), 
             "exec", "-T", MALICIOUS_NS_CONTAINER, "test", "-f", "/etc/nsd/zones/attack.er.signed"],
            f"Health check ({i+1}/30)...",
            timeout=5
        )
        if result and result.returncode == 0:
            print("[lab] Services are healthy!")
            return True
        time.sleep(2)
    
    print("[lab] WARNING: Services did not become healthy within 60s")
    return False

def lab_collect():
    """Run metric collectors."""
    print("\n[lab] ========== METRIC COLLECTION ==========")
    
    collectors = [
        ("walk_latency", PROJECT_ROOT / "eval" / "impl" / "nsec_zone_walking" / "collect_walk_latency.py"),
        ("information_leakage", PROJECT_ROOT / "eval" / "impl" / "nsec_zone_walking" / "collect_information_leakage_surface.py"),
    ]
    
    results = {}
    for name, script in collectors:
        print(f"\n[lab] Running collector: {name}")
        if not script.exists():
            print(f"[lab] ERROR: Script not found: {script}")
            results[name] = False
            continue
        
        result = run_cmd(
            ["python", str(script)],
            f"Executing {name} collector...",
            timeout=120
        )
        
        results[name] = result and result.returncode == 0
        print(f"[lab] {name}: {'SUCCESS' if results[name] else 'FAILED'}")
    
    return results

def lab_visualize():
    """Generate visualizations."""
    print("\n[lab] ========== VISUALIZATION ==========")
    
    viz_script = PROJECT_ROOT / "eval" / "impl" / "nsec_zone_walking" / "visualise_zone_walking.py"
    
    if not viz_script.exists():
        print(f"[lab] ERROR: Script not found: {viz_script}")
        return False
    
    result = run_cmd(
        ["python", str(viz_script)],
        "Generating visualizations...",
        timeout=60
    )
    
    success = result and result.returncode == 0
    print(f"[lab] Visualization: {'SUCCESS' if success else 'FAILED'}")
    return success

def lab_teardown():
    """Bring down the zone-walk lab."""
    print("\n[lab] ========== ZONE WALK LAB TEARDOWN ==========")
    
    cmd = ["docker", "compose", "-f", str(ZONE_WALK_DIR / "docker-compose.yml"), 
           "down"]
    
    result = run_cmd(cmd, "Tearing down zone-walk lab...", timeout=30)
    
    return result and result.returncode == 0

def main():
    """Main lab orchestration routine."""
    print("=" * 60)
    print("PHASE 5: NSEC Zone Walking Lab Orchestration")
    print("=" * 60)
    
    try:
        # Startup
        if not lab_startup():
            print("[lab] Lab startup failed, but continuing...")
        
        # Collect metrics
        collect_results = lab_collect()
        
        # Visualize
        viz_success = lab_visualize()
        
        # Summary
        print("\n" + "=" * 60)
        print("COLLECTION SUMMARY")
        print("=" * 60)
        for name, success in collect_results.items():
            status = "✓ PASSED" if success else "✗ FAILED"
            print(f"  {name}: {status}")
        print(f"  Visualization: {'✓ PASSED' if viz_success else '✗ FAILED'}")
        
        all_success = all(collect_results.values()) and viz_success
        
    finally:
        # Teardown (always attempt)
        lab_teardown()
    
    return 0 if all_success else 1

if __name__ == "__main__":
    sys.exit(main())
