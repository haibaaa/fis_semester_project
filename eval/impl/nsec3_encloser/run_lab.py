#!/usr/bin/env python3
"""
Phase 5 Lab Management: NSEC3 Encloser (CVE-2023-50868)
Orchestrates lab startup, CPU spike collection, and teardown.
"""

import subprocess
import time
import sys
from pathlib import Path

# Configuration
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
NSEC3_LAB_DIR = PROJECT_ROOT / "nsec3-lab"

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
    """Bring up the NSEC3 encloser lab."""
    print("[lab] ========== NSEC3 ENCLOSER LAB STARTUP ==========")
    
    # Compose up
    cmd = ["docker", "compose", "-f", str(NSEC3_LAB_DIR / "docker-compose.yml"), 
           "up", "-d", "--build"]
    
    result = run_cmd(cmd, "Building and starting NSEC3 encloser lab...", timeout=300)
    
    if result is None or result.returncode != 0:
        print("[lab] STARTUP PARTIAL - will attempt to continue")
    
    # Wait for services to be healthy
    print("[lab] Waiting for services to be healthy...")
    for i in range(30):
        # Check if victim-resolver is healthy
        result = run_cmd(
            ["docker", "compose", "-f", str(NSEC3_LAB_DIR / "docker-compose.yml"), 
             "exec", "-T", "victim-resolver", "nslookup", "localhost"],
            f"Health check ({i+1}/30)...",
            timeout=5
        )
        if result and result.returncode == 0:
            print("[lab] Services are healthy!")
            return True
        time.sleep(2)
    
    print("[lab] WARNING: Services did not become healthy within 60s (continuing anyway)")
    return True

def lab_collect():
    """Run metric collectors."""
    print("\n[lab] ========== METRIC COLLECTION ==========")
    
    collectors = [
        ("cpu_spike", PROJECT_ROOT / "eval" / "impl" / "nsec3_encloser" / "collect_cpu_spike.py"),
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
            timeout=180
        )
        
        results[name] = result and result.returncode == 0
        print(f"[lab] {name}: {'SUCCESS' if results[name] else 'FAILED'}")
    
    return results

def lab_visualize():
    """Generate visualizations."""
    print("\n[lab] ========== VISUALIZATION ==========")
    
    viz_script = PROJECT_ROOT / "eval" / "impl" / "nsec3_encloser" / "visualise_nsec3_encloser.py"
    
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
    """Bring down the NSEC3 encloser lab."""
    print("\n[lab] ========== NSEC3 ENCLOSER LAB TEARDOWN ==========")
    
    cmd = ["docker", "compose", "-f", str(NSEC3_LAB_DIR / "docker-compose.yml"), 
           "down"]
    
    result = run_cmd(cmd, "Tearing down NSEC3 encloser lab...", timeout=30)
    
    return result and result.returncode == 0

def main():
    """Main lab orchestration routine."""
    print("=" * 60)
    print("PHASE 5: NSEC3 Encloser Lab Orchestration (CVE-2023-50868)")
    print("=" * 60)
    
    try:
        # Startup
        if not lab_startup():
            print("[lab] Lab startup had issues, but continuing...")
        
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
