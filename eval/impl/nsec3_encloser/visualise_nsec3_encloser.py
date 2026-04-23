#!/usr/bin/env python3
"""
Visualisation: NSEC3 Encloser Metrics (CVE-2023-50868)
Generates plots for all four retained metrics:
  - cpu_spike: time-series CPU utilisation
  - legitimate_query_loss: bar chart baseline vs attack loss rates
  - hash_computation_cost: baseline vs attack RTT comparison
  - saturation_threshold: CPU % vs attack QPS step-ramp curve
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
    import matplotlib.patches as mpatches
    import numpy as np
except ImportError:
    print("ERROR: matplotlib and numpy required. Run: uv run --with matplotlib --with numpy <script>")
    sys.exit(1)

RESULTS_DIR = Path(__file__).parent.parent / "results" / "nsec3_encloser"


def read_csv(filepath):
    if not filepath.exists():
        print(f"WARNING: {filepath} not found")
        return []
    with open(filepath, newline="") as f:
        return list(csv.DictReader(f))


# ── 1. CPU Spike ─────────────────────────────────────────────────────────────
def plot_cpu_spike():
    data = read_csv(RESULTS_DIR / "cpu_spike.csv")
    if not data:
        print("[viz] No cpu_spike data"); return False

    elapsed  = [float(r["elapsed_seconds"]) for r in data]
    cpu      = [float(r["cpu_percent"])     for r in data]
    phases   = [r["description"]            for r in data]

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(elapsed, cpu, lw=2, color="#2B6CB0", marker="o", ms=3, label="Resolver CPU %")

    atk_idx = [i for i, p in enumerate(phases) if p == "attack_active"]
    if atk_idx:
        ax.axvspan(elapsed[atk_idx[0]], elapsed[atk_idx[-1]], alpha=0.15, color="red", label="Attack Window")
        peak_i   = max(atk_idx, key=lambda i: cpu[i])
        peak_cpu = cpu[peak_i]
        ax.annotate(f"Peak: {peak_cpu:.1f}%",
                    xy=(elapsed[peak_i], peak_cpu),
                    xytext=(elapsed[peak_i] + 3, peak_cpu - 15),
                    arrowprops=dict(arrowstyle="->", color="red", lw=1.5),
                    fontsize=11, fontweight="bold", color="red")

    ax.axhline(72,  color="orange",  ls="--", lw=2, label='Theoretical 72x threshold (nsec3_attack_paper.md)')
    ax.axhline(90,  color="darkred", ls=":",  lw=2, label='Saturation threshold (90%)')

    ax.set_xlabel("Elapsed Time (seconds)", fontsize=12)
    ax.set_ylabel("CPU Utilisation (%)", fontsize=12)
    ax.set_title("CPU Spike During NSEC3-Encloser Attack — CVE-2023-50868", fontsize=14, fontweight="bold")
    ax.set_ylim([0, max(max(cpu) * 1.1, 110)])
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10)
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "cpu_spike.png", dpi=300)
    plt.savefig(RESULTS_DIR / "cpu_spike.svg")
    plt.close()
    print("[viz] cpu_spike saved")
    return True


# ── 2. Legitimate Query Loss ──────────────────────────────────────────────────
def plot_legitimate_query_loss():
    data = read_csv(RESULTS_DIR / "legitimate_query_loss.csv")
    if not data:
        print("[viz] No query_loss data"); return False

    baseline_rows = [r for r in data if r["phase"] == "baseline"]
    attack_rows   = [r for r in data if r["phase"] == "attack_active"]

    def loss_pct(rows):
        if not rows: return 0.0
        return (1 - sum(int(r["success"]) for r in rows) / len(rows)) * 100

    bl_loss  = loss_pct(baseline_rows)
    atk_loss = loss_pct(attack_rows)

    fig, ax = plt.subplots(figsize=(8, 6))
    bars = ax.bar(["Baseline", "Attack Active"], [bl_loss, atk_loss],
                  color=["#2F855A", "#C53030"], width=0.4, edgecolor="black")
    ax.axhline(2.7,  color="steelblue", ls="--", lw=2, label="Theoretical lower bound: 2.7% (nsec3_attack_paper.md)")
    ax.axhline(30.0, color="orange",    ls="--", lw=2, label="Theoretical upper bound: 30%")
    for bar, val in zip(bars, [bl_loss, atk_loss]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                f"{val:.1f}%", ha="center", fontsize=13, fontweight="bold")
    ax.set_ylabel("Query Loss Rate (%)", fontsize=12)
    ax.set_ylim([0, 40])
    ax.set_title("Legitimate Query Loss — NSEC3-Encloser (CVE-2023-50868)", fontsize=13, fontweight="bold")
    ax.legend(fontsize=10)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "legitimate_query_loss.png", dpi=300)
    plt.savefig(RESULTS_DIR / "legitimate_query_loss.svg")
    plt.close()
    print("[viz] legitimate_query_loss saved")
    return True


# ── 3. Hash Computation Cost ──────────────────────────────────────────────────
def plot_hash_computation_cost():
    data = read_csv(RESULTS_DIR / "hash_computation_cost.csv")
    if not data:
        print("[viz] No hash_cost data"); return False

    bl_rtt  = [float(r["rtt_ms"]) for r in data if r["phase"] == "baseline" and r["query_success"] == "1"]
    atk_rtt = [float(r["rtt_ms"]) for r in data if r["phase"] == "attack_style" and r["query_success"] == "1"]
    hash_us = [float(r["estimated_hash_overhead_us"]) for r in data if r["phase"] == "attack_style" and r["query_success"] == "1"]

    fig, axes = plt.subplots(1, 2, figsize=(13, 6))

    # Left: RTT comparison
    ax = axes[0]
    labels = ["Baseline\n(existing name)", "Attack-style\n(non-existent)"]
    means  = [np.mean(bl_rtt) if bl_rtt else 0, np.mean(atk_rtt) if atk_rtt else 0]
    stds   = [np.std(bl_rtt)  if bl_rtt else 0, np.std(atk_rtt)  if atk_rtt else 0]
    bars = ax.bar(labels, means, yerr=stds, color=["#2F855A", "#C53030"],
                  capsize=6, edgecolor="black", width=0.5)
    ax.set_ylabel("Round-Trip Time (ms)", fontsize=12)
    ax.set_title("Query RTT: Baseline vs NSEC3 Attack-Style", fontsize=12, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    for bar, m in zip(bars, means):
        ax.text(bar.get_x() + bar.get_width()/2, m + max(stds)*0.05,
                f"{m:.0f} ms", ha="center", fontsize=11)

    # Right: Per-iteration overhead distribution
    ax2 = axes[1]
    if hash_us:
        ax2.hist(hash_us, bins=15, color="#744210", edgecolor="black", alpha=0.8)
        ax2.axvline(np.mean(hash_us), color="red", ls="--", lw=2,
                    label=f"Mean: {np.mean(hash_us):.0f} µs")
        ax2.set_xlabel("Estimated Hash Overhead per Iteration (µs)", fontsize=11)
        ax2.set_ylabel("Frequency", fontsize=12)
        ax2.set_title("SHA-1 Iteration Cost Distribution", fontsize=12, fontweight="bold")
        ax2.legend(fontsize=10)
        ax2.grid(alpha=0.3)
        ax2.text(0.02, 0.95,
                 'Source: nsec3_attack_paper.md\n"Asymmetric computation model"',
                 transform=ax2.transAxes, fontsize=9, va="top",
                 bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.8))

    fig.suptitle("Hash Computation Cost — NSEC3-Encloser (CVE-2023-50868)", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "hash_computation_cost.png", dpi=300)
    plt.savefig(RESULTS_DIR / "hash_computation_cost.svg")
    plt.close()
    print("[viz] hash_computation_cost saved")
    return True


# ── 4. Saturation Threshold ───────────────────────────────────────────────────
def plot_saturation_threshold():
    data = read_csv(RESULTS_DIR / "saturation_threshold.csv")
    if not data:
        print("[viz] No saturation_threshold data"); return False

    qps      = [int(r["attack_qps"])          for r in data]
    mean_cpu = [float(r["mean_cpu_percent"])   for r in data]
    max_cpu  = [float(r["max_cpu_percent"])    for r in data]

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(qps, mean_cpu, lw=2, color="#2B6CB0", marker="o", ms=6, label="Mean CPU %")
    ax.plot(qps, max_cpu,  lw=2, color="#C53030", marker="s", ms=6, ls="--", label="Peak CPU %")
    ax.axhline(90, color="orange", ls="--", lw=2, label="Saturation threshold (90%)")
    ax.axvline(500, color="gray", ls=":", lw=2, label="Theoretical saturation: 500 QPS (nsec3_attack_paper.md)")

    # Shade the saturation zone
    sat_qps = next((r["attack_qps"] for r in data if float(r["max_cpu_percent"]) >= 90), None)
    if sat_qps:
        ax.axvspan(int(sat_qps), max(qps), alpha=0.1, color="red", label=f"Observed saturation zone (≥{sat_qps} QPS)")

    ax.set_xlabel("Attack Rate (QPS)", fontsize=12)
    ax.set_ylabel("Resolver CPU Utilisation (%)", fontsize=12)
    ax.set_title("Saturation Threshold — NSEC3-Encloser (CVE-2023-50868)", fontsize=13, fontweight="bold")
    ax.set_ylim([0, max(max(max_cpu) * 1.1, 110)])
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10)
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "saturation_threshold.png", dpi=300)
    plt.savefig(RESULTS_DIR / "saturation_threshold.svg")
    plt.close()
    print("[viz] saturation_threshold saved")
    return True


def main():
    print("[viz] NSEC3 Encloser — generating all plots...")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    results = [
        plot_cpu_spike(),
        plot_legitimate_query_loss(),
        plot_hash_computation_cost(),
        plot_saturation_threshold(),
    ]
    ok = sum(1 for r in results if r)
    print(f"[viz] Done: {ok}/{len(results)} plots generated successfully")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
