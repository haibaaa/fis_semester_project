# Implementation Plan: Information Leakage Surface
**Vulnerability:** nsec_zone_walking
**TOML Spec Reference:** `eval/spec/nsec_zone_walking.toml`
**Metric File Reference:** `eval/evaluations/nsec_zone_walking/information_leakage_surface.md`

## Data Source
- **Primary:** Parsed label list from `ldns-zwalk` stdout output
- **Secondary / Validation:** Zone file at `zone-walk/malicious-ns/attack.er.zone` as ground truth for label cardinality and sensitivity keywords
- **Rationale:** The NSEC walk produces the recovered labels directly; matching them against a predefined sensitivity vocabulary (derived from operational threat models) quantifies the reconnaissance surface.

## Collection Mechanism
- **Method:** Execute `ldns-zwalk`, capture and parse stdout for all recovered labels, filter against a sensitivity vocabulary, aggregate counts
- **Sampling Frequency:** Single collection per walk execution
- **Collection Script:** `eval/impl/nsec_zone_walking/collect_information_leakage_surface.py`

## Race Conditions & Timing Risks
- **Label set completeness:** Incomplete NSEC traversal due to network errors or tool timeout will understate the leakage surface.
  - *Mitigation:* Run the walk until completion; verify final label count against the zone file. Log any truncation events.
- **Sensitivity vocabulary accuracy:** The predefined keywords may miss contextually sensitive labels not explicitly enumerated.
  - *Mitigation:* Document the vocabulary derivation and acknowledge that the metric captures a lower bound on operational sensitivity rather than the full semantic risk.

## Output Schema
```csv
timestamp_utc,total_labels_recovered,sensitive_labels_found,sensitivity_keywords_matched,leakage_ratio,label_list
2026-04-24T12:00:00Z,18,"admin,api,vpn,intranet",4,0.222,"ns1:reserved,www:public,api:sensitive,db:sensitive,vpn:sensitive,files:public,admin:sensitive,intranet:sensitive,mail:public,backup:internal,staging:internal,dev:internal,portal:public,git:internal,ci:internal,cdn:public,status:public,ops:sensitive"
```

## Required Python Libraries

```
subprocess               # built-in; for docker exec invocation
json                     # built-in; for structured output
re                       # built-in; for pattern matching
datetime                 # built-in; for timestamps
```

## Visualisation Plan

- **Plot Type:** Horizontal bar chart showing total recovered labels vs. sensitive subset
- **X-Axis:** Label count
- **Y-Axis:** Category (e.g., "Total", "Sensitive: admin/api/vpn", "Sensitive: internal ops", "Non-sensitive")
- **Annotations:**
  - Ground-truth label count from zone file
  - Sensitivity vocabulary used (enumerated in legend)
  - Citation: `"Threat model reference: zone_walking.md § 3 'Treasure Map'"`

## Acceptance Criteria

- **Label recovery:** Recovered label set includes all 18 labels from the lab zone (or 90%+ coverage if some RR types are filtered)
- **Sensitivity detection:** At least 3 of the predefined sensitive keywords (e.g., `admin`, `api`, `vpn`) are matched in the recovered set
- **Reproducibility:** The sensitivity analysis is repeatable—running the collection script twice with the same vocabulary yields identical categorization
- **Exit status:** Collection script returns exit code 0 and produces a non-empty CSV
