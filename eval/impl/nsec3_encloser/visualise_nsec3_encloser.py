#!/usr/bin/env python3
"""
Visualisation: NSEC3 Encloser Metrics
Generates plots from collected CPU spike data.
"""

import csv
import sys
from pathlib import Path
from datetime import datetime

try:
    import matplotlib.pyplot as plt
    import numpy as np
except ImportError:
    print("ERROR: matplotlib and numpy are required. Install with: uv add matplotlib numpy")
    sys.exit(1)

# Configuration
RESULTS_DIR = Path(__file__).parent.parent / "results" / "nsec3_encloser"
CPU_SPIKE_CSV = RESULTS_DIR / "cpu_spike.csv"

def read_csv(filepath):
    """Read CSV file into list of dicts."""
    if not filepath.exists():
        print(f"WARNING: {filepath} does not exist")
        return []
    
    try:
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            return list(reader)
    except Exception as e:
        print(f"ERROR reading {filepath}: {e}")
        return []

def plot_cpu_spike():
    """Plot CPU spike time series data."""
    data = read_csv(CPU_SPIKE_CSV)
    if not data:
        print("[viz] No cpu_spike data to plot")
        return False
    
    try:
        # Convert data
        elapsed = [float(row['elapsed_seconds']) for row in data]
        cpu_percent = [float(row['cpu_percent']) for row in data]
        descriptions = [row['description'] for row in data]
        
        # Identify phase transitions
        baseline_indices = [i for i, d in enumerate(descriptions) if d == "baseline"]
        attack_indices = [i for i, d in enumerate(descriptions) if d == "attack_active"]
        
        # Create figure
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # Plot CPU line
        ax.plot(elapsed, cpu_percent, linewidth=2, color='steelblue', marker='o', markersize=3, label='Resolver CPU %')
        
        # Shade attack window
        if attack_indices:
            attack_start = elapsed[attack_indices[0]]
            attack_end = elapsed[attack_indices[-1]]
            ax.axvspan(attack_start, attack_end, alpha=0.2, color='red', label='Attack Window')
        
        # Add reference lines
        ax.axhline(y=72, color='orange', linestyle='--', linewidth=2, label='Theoretical 72x CPU (from baseline ~1%)')
        ax.axhline(y=90, color='darkred', linestyle=':', linewidth=2, label='Saturation Threshold (90%)')
        
        # Labels and formatting
        ax.set_xlabel('Elapsed Time (seconds)', fontsize=12)
        ax.set_ylabel('CPU Utilisation (%)', fontsize=12)
        ax.set_title('CPU Spike During NSEC3-Encloser Attack — CVE-2023-50868', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper left', fontsize=10)
        ax.set_ylim([0, max(max(cpu_percent) * 1.1, 110)])
        
        # Add text annotation
        if attack_indices:
            peak_idx = max(attack_indices, key=lambda i: cpu_percent[i])
            peak_cpu = cpu_percent[peak_idx]
            ax.annotate(f'Peak: {peak_cpu:.1f}%', 
                       xy=(elapsed[peak_idx], peak_cpu),
                       xytext=(elapsed[peak_idx] + 5, peak_cpu - 10),
                       arrowprops=dict(arrowstyle='->', color='red', lw=1.5),
                       fontsize=11, fontweight='bold', color='red')
        
        plt.tight_layout()
        
        # Save plots
        png_path = RESULTS_DIR / "cpu_spike.png"
        svg_path = RESULTS_DIR / "cpu_spike.svg"
        
        plt.savefig(png_path, dpi=300, format='png')
        plt.savefig(svg_path, format='svg')
        
        print(f"[viz] Saved: {png_path}")
        print(f"[viz] Saved: {svg_path}")
        
        plt.close()
        return True
        
    except Exception as e:
        print(f"ERROR plotting cpu_spike: {e}")
        return False

def main():
    """Main visualization routine."""
    print("[viz] Starting NSEC3 visualization generation...")
    
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    
    success = plot_cpu_spike()
    print(f"[viz] Visualization: {'SUCCESS' if success else 'FAILED'}")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
