# Metric: CPU Spike

## Description
This metric measures resolver CPU utilisation during the NSEC3-encloser attack window, expressed as a percentage over time. It captures the availability impact of adversarial closest-encloser proof validation at the resolver implementation layer.

## Theoretical Basis
**Source:** `/papers/nsec3_attack_paper.md`, Section: `Abstract`
"the NSEC3-encloser attack can still create a 72x increase in CPU instruction count"

## Measurement Approach
The lab described in `/docs/nsec3-encloser/setup-and-execution.md` will execute `docker compose exec attacker python3 /usr/local/bin/attack.py --rate 500 --duration 60`. Resolver utilisation will be sampled through container runtime metrics and exported as a timestamped time series suitable for peak and sustained-usage analysis.

## Expected Outcome
The victim resolver should approach saturation of a single CPU core during the active attack interval, materially confirming that NSEC3 closest-encloser verification induces resolver resource exhaustion even when RFC iteration limits are respected.

## Operationalisation Risk
CPU percentage is a host-level proxy rather than a direct instruction-count measurement. Container scheduling, multi-core accounting conventions, and background activity can therefore shift the observed utilisation away from the paper's instruction-amplification ratio.
