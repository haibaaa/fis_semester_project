#!/usr/bin/env python3
"""
Visualisation: NSEC Zone Walking Metrics
Generates plots from collected CSV data.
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
RESULTS_DIR = Path(__file__).parent.parent / "results" / "nsec_zone_walking"
WALK_LATENCY_CSV = RESULTS_DIR / "walk_latency.csv"
INFO_LEAKAGE_CSV = RESULTS_DIR / "information_leakage_surface.csv"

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

def plot_walk_latency():
    """Plot walk latency data."""
    data = read_csv(WALK_LATENCY_CSV)
    if not data:
        print("[viz] No walk_latency data to plot")
        return False
    
    try:
        # Convert data
        elapsed_times = [float(row['elapsed_seconds']) for row in data]
        labels_recovered = [int(row['labels_recovered']) for row in data]
        run_numbers = list(range(1, len(data) + 1))
        
        # Create figure with subplots
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        
        # Plot 1: Elapsed time per run
        ax1.bar(run_numbers, elapsed_times, color='steelblue', alpha=0.7)
        ax1.set_xlabel('Run Number')
        ax1.set_ylabel('Elapsed Time (seconds)')
        ax1.set_title('Walk Latency — NSEC Zone Walking')
        ax1.grid(True, alpha=0.3)
        
        # Add horizontal reference line for theoretical expectation
        mean_latency = sum(elapsed_times) / len(elapsed_times)
        ax1.axhline(y=mean_latency, color='red', linestyle='--', label=f'Mean: {mean_latency:.3f}s')
        ax1.legend()
        
        # Plot 2: Labels recovered per run
        ax2.bar(run_numbers, labels_recovered, color='darkgreen', alpha=0.7)
        ax2.set_xlabel('Run Number')
        ax2.set_ylabel('Labels Recovered')
        ax2.set_title('Label Count Consistency — NSEC Zone Walking')
        ax2.grid(True, alpha=0.3)
        
        # Add theoretical reference
        expected_labels = 18  # from zone-walk
        ax2.axhline(y=expected_labels, color='orange', linestyle='--', label=f'Expected: {expected_labels}')
        ax2.legend()
        
        plt.tight_layout()
        
        # Save plots
        png_path = RESULTS_DIR / "walk_latency.png"
        svg_path = RESULTS_DIR / "walk_latency.svg"
        
        plt.savefig(png_path, dpi=300, format='png')
        plt.savefig(svg_path, format='svg')
        
        print(f"[viz] Saved: {png_path}")
        print(f"[viz] Saved: {svg_path}")
        
        plt.close()
        return True
        
    except Exception as e:
        print(f"ERROR plotting walk_latency: {e}")
        return False

def plot_information_leakage():
    """Plot information leakage data."""
    data = read_csv(INFO_LEAKAGE_CSV)
    if not data:
        print("[viz] No information_leakage data to plot")
        return False
    
    try:
        # Convert data
        run_numbers = list(range(1, len(data) + 1))
        total_labels = [int(row['total_labels_recovered']) for row in data]
        sensitive_labels = [int(row['sensitive_labels_found']) for row in data]
        internal_labels = [int(row['internal_labels_found']) for row in data]
        public_labels = [int(row['public_labels_found']) for row in data]
        
        # Create figure
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Stacked bar chart
        x = np.arange(len(run_numbers))
        width = 0.6
        
        ax.bar(x, sensitive_labels, width, label='Sensitive', color='#d62728', alpha=0.8)
        ax.bar(x, internal_labels, width, bottom=np.array(sensitive_labels), 
               label='Internal', color='#ff7f0e', alpha=0.8)
        ax.bar(x, public_labels, width, 
               bottom=np.array(sensitive_labels) + np.array(internal_labels),
               label='Public', color='#2ca02c', alpha=0.8)
        
        ax.set_xlabel('Run Number')
        ax.set_ylabel('Label Count')
        ax.set_title('Information Leakage Surface — NSEC Zone Walking')
        ax.set_xticks(x)
        ax.set_xticklabels(run_numbers)
        ax.legend()
        ax.grid(True, alpha=0.3, axis='y')
        
        # Add text annotations with percentages
        for i, total in enumerate(total_labels):
            sens_pct = (sensitive_labels[i] / total * 100) if total > 0 else 0
            ax.text(i, total + 0.5, f'{sens_pct:.0f}%\nsensitive', 
                   ha='center', va='bottom', fontsize=9, fontweight='bold', color='#d62728')
        
        plt.tight_layout()
        
        # Save plots
        png_path = RESULTS_DIR / "information_leakage_surface.png"
        svg_path = RESULTS_DIR / "information_leakage_surface.svg"
        
        plt.savefig(png_path, dpi=300, format='png')
        plt.savefig(svg_path, format='svg')
        
        print(f"[viz] Saved: {png_path}")
        print(f"[viz] Saved: {svg_path}")
        
        plt.close()
        return True
        
    except Exception as e:
        print(f"ERROR plotting information_leakage: {e}")
        return False

def main():
    """Main visualization routine."""
    print("[viz] Starting visualization generation...")
    
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    
    results = []
    results.append(("walk_latency", plot_walk_latency()))
    results.append(("information_leakage", plot_information_leakage()))
    
    success_count = sum(1 for _, success in results if success)
    print(f"[viz] Visualization: {success_count}/{len(results)} plots generated successfully")
    
    return 0 if success_count == len(results) else 1

if __name__ == "__main__":
    sys.exit(main())
