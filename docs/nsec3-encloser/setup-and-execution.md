# NSEC3-Encloser: Setup and Execution

## Environmental Methodology

The NSEC3-Encloser (CVE-2023-50868) evaluation is conducted within a controlled Docker network topology. This ensures precise, isolated measurement of CPU utilisation metrics without host-level scheduling interference. The environment is segregated into three distinct containers on an internal `bridge` network:

- **Victim Resolver (Unbound)**: The recursive resolver targeted by the CPU exhaustion attack.
- **Attacker**: The container executing the adversarial queries.
- **Malicious Nameserver (NSD)**: A custom-configured authoritative nameserver designed to serve maliciously crafted NSEC3 responses.

## Component Architecture and Tooling Rationale

1. **Resolver (Unbound 1.17.1)**: Unbound version 1.17.1 is intentionally selected to establish the vulnerable methodological baseline. Its cryptographic validation pipeline (specifically the NSEC3 hash computation module) is isolated within the container to accurately measure the CPU exhaustion vector described in CVE-2023-50868.
2. **Authoritative Nameserver (NSD)**: NSD is utilised because it affords precise, static configuration of DNSSEC zones. It allows us to sign a zone with an artificially inflated NSEC3 iteration count (150 iterations) to maximise the asymmetric computation cost on the resolver.
3. **Attack Script (Python)**: The attack is orchestrated via Python to ensure high-concurrency, asynchronous query generation, which is required to saturate the resolver's CPU.

## Execution Procedure

### 1. Lab Initialisation and Zone Signing
The lab must be initialized and the malicious zone must be signed with the inflated NSEC3 parameters before the attack begins:
```bash
cd nsec3-lab
docker compose up -d malicious-ns
docker compose exec malicious-ns /etc/nsd/sign_zone.sh
docker compose up -d victim-resolver attacker
```

### 2. Traffic and Resource Monitoring
Before launching the attack, CPU polling is initiated against the victim resolver to establish a baseline:
```bash
docker stats --no-stream --format "{{.CPUPerc}}" victim-resolver
```

### 3. Attack Execution
The Python attack script is executed to flood the resolver with queries for non-existent domains under the malicious zone:
```bash
docker compose exec attacker python3 /attack/attack.py --rate 500 --duration 60
```

### 4. Teardown and Post-Processing
After the metric collection (e.g., CPU spikes, legitimate query loss) concludes:
```bash
docker compose down -v
```
