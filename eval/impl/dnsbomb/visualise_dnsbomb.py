#!/usr/bin/env python3
"""
Visualisation: DNSBOMB Metrics (CVE-2024-25617)
Generates plots for all five DNSBOMB metrics.
"""

import csv
import sys
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", r"C:\Temp\matplotlib-cache")

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
except ImportError:
    print("ERROR: matplotlib and numpy required.")
    sys.exit(1)

RESULTS_DIR = Path(__file__).parent.parent / "results" / "dnsbomb"

def read_csv(filename):
    filepath = RESULTS_DIR / filename
    if not filepath.exists():
        print(f"WARNING: {filepath} not found")
        return []
    with open(filepath, newline="") as f:
        return list(csv.DictReader(f))

def plot_attacker_bandwidth_cost():
    data = read_csv("attacker_bandwidth_cost.csv")
    if not data: return False
    runs = [f"Run {i+1}" for i in range(len(data))]
    bw = [float(r["avg_bandwidth_kbps"]) for r in data]
    
    fig, ax = plt.subplots(figsize=(8, 6))
    bars = ax.bar(runs, bw, color="#2B6CB0", width=0.4, edgecolor="black")
    ax.axhline(426.0, color="orange", ls="--", lw=2, label="Paper reference (Internet scale): ~426 Kb/s")
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, f"{bar.get_height():.1f} Kb/s", ha="center")
    
    ax.set_ylabel("Attacker Bandwidth (Kb/s)", fontsize=12)
    ax.set_title("Attacker Bandwidth Cost — DNSBOMB (CVE-2024-25617)", fontsize=13, fontweight="bold")
    ax.legend()
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "attacker_bandwidth_cost.png", dpi=300)
    plt.savefig(RESULTS_DIR / "attacker_bandwidth_cost.svg")
    plt.close()
    print("[viz] attacker_bandwidth_cost saved")
    return True

def plot_accumulation_efficiency():
    data = read_csv("accumulation_efficiency.csv")
    if not data: return False
    runs = [f"Run {i+1}" for i in range(len(data))]
    pce = [float(r["accumulation_ratio_pce"]) for r in data]
    
    fig, ax = plt.subplots(figsize=(8, 6))
    bars = ax.bar(runs, pce, color="#C53030", width=0.4, edgecolor="black")
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5, f"{bar.get_height():.0f}x", ha="center")
    
    ax.set_ylabel("Accumulation Ratio (PCE)", fontsize=12)
    ax.set_title("Accumulation Efficiency — DNSBOMB (CVE-2024-25617)", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "accumulation_efficiency.png", dpi=300)
    plt.savefig(RESULTS_DIR / "accumulation_efficiency.svg")
    plt.close()
    print("[viz] accumulation_efficiency saved")
    return True

def plot_pulse_magnitude():
    data = read_csv("pulse_magnitude.csv")
    if not data: return False
    runs = [f"Run {i+1}" for i in range(len(data))]
    peak = [float(r["peak_bandwidth_mbps"]) for r in data]
    baseline = [float(r["baseline_bandwidth_mbps"]) for r in data]
    
    fig, ax = plt.subplots(figsize=(8, 6))
    x = np.arange(len(runs))
    width = 0.35
    
    ax.bar(x - width/2, peak, width, label='Peak Bandwidth (Mb/s)', color="#C53030", edgecolor="black")
    ax.bar(x + width/2, baseline, width, label='Baseline Bandwidth (Mb/s)', color="#4A5568", edgecolor="black")
    
    ax.set_ylabel("Bandwidth (Mb/s)", fontsize=12)
    ax.set_title("Pulse Magnitude — DNSBOMB (CVE-2024-25617)", fontsize=13, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(runs)
    ax.legend()
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "pulse_magnitude.png", dpi=300)
    plt.savefig(RESULTS_DIR / "pulse_magnitude.svg")
    plt.close()
    print("[viz] pulse_magnitude saved")
    return True

def plot_pulse_duration():
    data = read_csv("pulse_duration.csv")
    if not data: return False
    runs = [f"Run {i+1}" for i in range(len(data))]
    duration = [float(r["pulse_duration_ms"]) for r in data]
    
    fig, ax = plt.subplots(figsize=(8, 6))
    bars = ax.bar(runs, duration, color="#2F855A", width=0.4, edgecolor="black")
    ax.axhline(50.0, color="orange", ls="--", lw=2, label="Paper reference: ~50 ms")
    
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, f"{bar.get_height():.0f} ms", ha="center")
        
    ax.set_ylabel("Pulse Duration (ms)", fontsize=12)
    ax.set_title("Pulse Duration — DNSBOMB (CVE-2024-25617)", fontsize=13, fontweight="bold")
    ax.legend()
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "pulse_duration.png", dpi=300)
    plt.savefig(RESULTS_DIR / "pulse_duration.svg")
    plt.close()
    print("[viz] pulse_duration saved")
    return True

def plot_baf():
    data = read_csv("bandwidth_amplification_factor.csv")
    if not data: return False
    runs = [f"Run {i+1}" for i in range(len(data))]
    baf = [float(r["baf_measured"]) for r in data]
    
    fig, ax = plt.subplots(figsize=(8, 6))
    bars = ax.bar(runs, baf, color="#805AD5", width=0.4, edgecolor="black")
    ax.axhline(10200, color="orange", ls="--", lw=2, label="Theoretical BAF: 10,200x")
    
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 100, f"{bar.get_height():.0f}x", ha="center")
        
    ax.set_ylabel("Bandwidth Amplification Factor (BAF)", fontsize=12)
    ax.set_title("Bandwidth Amplification Factor — DNSBOMB (CVE-2024-25617)", fontsize=13, fontweight="bold")
    ax.legend()
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "bandwidth_amplification_factor.png", dpi=300)
    plt.savefig(RESULTS_DIR / "bandwidth_amplification_factor.svg")
    plt.close()
    print("[viz] bandwidth_amplification_factor saved")
    return True

def main():
    print("[viz] DNSBOMB — generating plots...")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    results = [
        plot_attacker_bandwidth_cost(),
        plot_accumulation_efficiency(),
        plot_pulse_magnitude(),
        plot_pulse_duration(),
        plot_baf()
    ]
    ok = sum(1 for r in results if r)
    print(f"[viz] Done: {ok}/{len(results)} plots generated")
    return 0 if all(results) else 1

if __name__ == "__main__":
    sys.exit(main())
