#!/usr/bin/env python3
"""
Metric Collection: Information Leakage Surface (NSEC Zone Walking)
Measures sensitive labels disclosed by the NSEC walk.
"""

import subprocess
import re
import json
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

# Configuration
LAB_DIR = Path(__file__).parent.parent.parent.parent / "zone-walk"
ATTACKER_CONTAINER = "attacker"
OUTPUT_DIR = Path(__file__).parent.parent / "results" / "nsec_zone_walking"
OUTPUT_CSV = OUTPUT_DIR / "information_leakage_surface.csv"

# Sensitivity vocabulary derived from zone-walk documentation and threat model
SENSITIVITY_VOCABULARY = {
    "admin": "sensitive",
    "api": "sensitive",
    "vpn": "sensitive",
    "ops": "sensitive",
    "intranet": "sensitive",
    "internal": "sensitive",
    "portal": "public",
    "backup": "internal",
    "staging": "internal",
    "dev": "internal",
    "git": "internal",
    "ci": "internal",
    "db": "sensitive",
    "files": "public",
    "cdn": "public",
    "mail": "public",
    "status": "public",
    "www": "public",
    "ns1": "reserved",
}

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
        print(f"Error checking container status: {e}")
        return False

def extract_labels_from_zwalk(zwalk_output):
    """Parse ldns-zwalk output to extract recovered labels."""
    labels = []
    for line in zwalk_output.strip().split('\n'):
        if not line or line.startswith(';'):
            continue
        # Extract label from NSEC line (typically: label.zone. IN NSEC ...)
        parts = line.split()
        if len(parts) >= 1:
            label = parts[0].rstrip('.')
            # Filter out the zone itself
            if label and label != 'attack.er' and not label.startswith('@'):
                labels.append(label)
    return labels

def classify_label_sensitivity(label, vocabulary):
    """Classify a label's sensitivity based on the vocabulary."""
    label_lower = label.lower()
    
    # Exact matches
    if label_lower in vocabulary:
        return vocabulary[label_lower]
    
    # Substring matches
    for keyword, classification in vocabulary.items():
        if keyword in label_lower:
            return classification
    
    return "unknown"

def collect_information_leakage():
    """Execute ldns-zwalk and analyze leaked labels."""
    print("[info_leakage] Starting collection...")
    
    # Verify container health
    if not check_container_running(ATTACKER_CONTAINER):
        print(f"ERROR: Container {ATTACKER_CONTAINER} is not running", file=sys.stderr)
        return None
    
    print(f"[info_leakage] Container {ATTACKER_CONTAINER} is healthy")
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    try:
        # Execute ldns-zwalk
        # ldns-zwalk @nameserver zone
        cmd = ["docker", "exec", ATTACKER_CONTAINER, "ldns-zwalk", "@malicious-ns", "attack.er"]
        
        print(f"[info_leakage] Executing: {' '.join(cmd)}")
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode != 0:
            print(f"WARNING: ldns-zwalk exited with code {result.returncode}", file=sys.stderr)
            if result.stderr:
                print(f"stderr: {result.stderr[:200]}", file=sys.stderr)
        
        # Parse labels
        all_labels = extract_labels_from_zwalk(result.stdout)
        
        # Classify by sensitivity
        sensitive_labels = []
        internal_labels = []
        public_labels = []
        
        label_classifications = {}
        for label in all_labels:
            classification = classify_label_sensitivity(label, SENSITIVITY_VOCABULARY)
            label_classifications[label] = classification
            
            if classification == "sensitive":
                sensitive_labels.append(label)
            elif classification == "internal":
                internal_labels.append(label)
            elif classification == "public":
                public_labels.append(label)
        
        # Build matched keywords string
        matched_keywords = set()
        for label in sensitive_labels:
            for keyword in SENSITIVITY_VOCABULARY.keys():
                if keyword in label.lower():
                    matched_keywords.add(keyword)
        
        result_dict = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "total_labels_recovered": len(all_labels),
            "sensitive_labels_found": len(sensitive_labels),
            "internal_labels_found": len(internal_labels),
            "public_labels_found": len(public_labels),
            "sensitivity_keywords_matched": len(matched_keywords),
            "leakage_ratio": round(len(sensitive_labels) / len(all_labels), 3) if all_labels else 0.0,
            "sensitive_labels_list": ",".join(sorted(sensitive_labels)),
            "matched_keywords": ",".join(sorted(matched_keywords)),
            "zwalk_status": "success" if result.returncode == 0 else f"error_{result.returncode}"
        }
        
        print(f"[info_leakage] Analysis completed:")
        print(f"  - Total labels: {len(all_labels)}")
        print(f"  - Sensitive labels: {len(sensitive_labels)} ({result_dict['leakage_ratio']*100:.1f}%)")
        print(f"  - Sensitive: {sensitive_labels}")
        print(f"  - Internal: {internal_labels}")
        print(f"  - Public: {public_labels}")
        print(f"  - Matched keywords: {sorted(matched_keywords)}")
        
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
        
        print(f"[info_leakage] Results written to {OUTPUT_CSV}")
        return True
    except Exception as e:
        print(f"ERROR writing CSV: {e}", file=sys.stderr)
        return False

def main():
    """Main collection routine."""
    print(f"[info_leakage] Phase 5: Collection started")
    print(f"[info_leakage] Sensitivity vocabulary: {len(SENSITIVITY_VOCABULARY)} keywords")
    
    result = collect_information_leakage()
    if result is None:
        print("[info_leakage] Collection FAILED", file=sys.stderr)
        return 1
    
    if not write_csv(result):
        print("[info_leakage] CSV write FAILED", file=sys.stderr)
        return 1
    
    print("[info_leakage] Collection SUCCEEDED")
    return 0

if __name__ == "__main__":
    sys.exit(main())
