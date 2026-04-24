#!/usr/bin/env python3
"""
Master Orchestration Script for DNSSEC Metrics Evaluation Framework
This script sequentially stands up the Docker labs, runs the metric collection,
generates the visualizations, and tears down the labs for all three attacks.
"""

import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

# Lab directories
NSEC_LAB = PROJECT_ROOT / "zone-walk"
NSEC3_LAB = PROJECT_ROOT / "nsec3-lab"
DNSBOMB_LAB = PROJECT_ROOT / "dnsbomb" / "dnsbomb-lab"

# Evaluation script directories
IMPL_DIR = PROJECT_ROOT / "eval" / "impl"
NSEC_IMPL = IMPL_DIR / "nsec_zone_walking"
NSEC3_IMPL = IMPL_DIR / "nsec3_encloser"
DNSBOMB_IMPL = IMPL_DIR / "dnsbomb"


def run_cmd(cmd, cwd=PROJECT_ROOT, check=True):
    print(f"\n[RUNNING] {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=check)


def run_uv_script(script_path):
    # Run the python script using uv with its required dependencies
    if not script_path.exists():
        print(f"[SKIP] {script_path.name} not found.")
        return

    # We use scapy, matplotlib, numpy, pandas where appropriate
    cmd = [
        "uv",
        "run",
        "--with",
        "scapy",
        "--with",
        "matplotlib",
        "--with",
        "numpy",
        "--with",
        "pandas",
        str(script_path),
    ]
    run_cmd(cmd, check=False)


def evaluate_nsec():
    print("\n" + "=" * 60)
    print("STARTING: NSEC Zone Walking Evaluation")
    print("=" * 60)

    try:
        # 1. Stand up lab
        run_cmd(["docker", "compose", "up", "-d"], cwd=NSEC_LAB)
        time.sleep(2)

        # 2. Run metrics
        for script in NSEC_IMPL.glob("collect_*.py"):
            run_uv_script(script)

        # 3. Visualise
        viz_script = NSEC_IMPL / "visualise_zone_walking.py"
        run_uv_script(viz_script)
    finally:
        # 4. Tear down
        run_cmd(["docker", "compose", "down", "-v"], cwd=NSEC_LAB)


def evaluate_nsec3():
    print("\n" + "=" * 60)
    print("STARTING: NSEC3-Encloser (CVE-2023-50868) Evaluation")
    print("=" * 60)

    try:
        # 1. Stand up lab & Sign Zone
        run_cmd(["docker", "compose", "up", "-d", "malicious-ns"], cwd=NSEC3_LAB)
        time.sleep(2)
        run_cmd(
            ["docker", "compose", "exec", "malicious-ns", "/sign_zone.sh"],
            cwd=NSEC3_LAB,
        )
        run_cmd(
            ["docker", "compose", "up", "-d", "victim-resolver", "attacker"],
            cwd=NSEC3_LAB,
        )
        time.sleep(2)

        # 2. Run metrics
        for script_name in [
            "collect_cpu_spike.py",
            "collect_saturation_threshold.py",
            "collect_legitimate_query_loss.py",
            "collect_hash_computation_cost.py",
        ]:
            run_uv_script(NSEC3_IMPL / script_name)

        # 3. Visualise
        viz_script = NSEC3_IMPL / "visualise_nsec3_encloser.py"
        run_uv_script(viz_script)
    finally:
        # 4. Tear down
        run_cmd(["docker", "compose", "down", "-v"], cwd=NSEC3_LAB)


def evaluate_dnsbomb():
    print("\n" + "=" * 60)
    print("STARTING: DNSBOMB (CVE-2024-25617) Evaluation")
    print("=" * 60)

    try:
        # 1. Stand up lab
        run_cmd(["docker", "compose", "up", "-d"], cwd=DNSBOMB_LAB)
        time.sleep(3)

        # 2. Run metrics
        for script_name in [
            "collect_attacker_bandwidth_cost.py",
            "collect_accumulation_efficiency.py",
            "collect_pulse_magnitude.py",
            "collect_pulse_duration.py",
            "collect_bandwidth_amplification_factor.py",
        ]:
            run_uv_script(DNSBOMB_IMPL / script_name)

        # 3. Visualise
        viz_script = DNSBOMB_IMPL / "visualise_dnsbomb.py"
        run_uv_script(viz_script)
    finally:
        # 4. Tear down
        run_cmd(["docker", "compose", "down", "-v"], cwd=DNSBOMB_LAB)


def main():
    print("============================================================")
    print("DNSSEC Metrics Evaluation Framework - Master Runner")
    print("============================================================")
    print("This script will execute the complete evaluation pipeline.")
    print("It will stand up Docker containers, run the Python metric scripts,")
    print("generate all PNG/SVG graphs, and tear down the environments.")
    print("All results will be saved to: eval/impl/results/")
    print("============================================================\n")

    time.sleep(2)

    try:
        evaluate_nsec()
        evaluate_nsec3()
        evaluate_dnsbomb()
    except KeyboardInterrupt:
        print("\n[!] Evaluation interrupted by user.")
        sys.exit(1)

    print("\n" + "=" * 60)
    print("ALL EVALUATIONS COMPLETE!")
    print(f"Graphs and CSVs are saved in: {IMPL_DIR / 'results'}")
    print("=" * 60)


if __name__ == "__main__":
    main()
