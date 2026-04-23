# NSEC Zone Walking: Setup and Execution

## Environmental Methodology

The NSEC Zone Walking empirical evaluation utilises an isolated, two-container Docker architecture. The deliberate use of Docker over traditional virtual machines ensures absolute file system determinism and reproducible routing configurations. The environment comprises:

- **Target Authoritative Server**: Running NSD, configured to serve a statically signed NSEC zone.
- **Attacker Client**: Running a Debian-based container equipped with the `ldnsutils` suite, specifically `ldns-zwalk`.

## Component Architecture and Tooling Rationale

1. **Authoritative Server (NSD)**: NSD is chosen for its strict adherence to RFC specifications and its lack of dynamic DNS (DDNS) complexity. This guarantees that the zone boundaries and NSEC chains remain entirely static during the enumeration, providing a scientifically stable target for the zone-walking algorithms.
2. **Attacker Tooling (`ldns-zwalk`)**: We utilise `ldns-zwalk` instead of manual `dig` scripting because it perfectly operationalises the theoretical Linked-List traversal described in the literature. It natively handles NSEC record boundary detection and recursive chasing without requiring manual packet parsing.
3. **Configuration**: The zone (`attack.er`) is signed with standard NSEC records (not NSEC3) to explicitly demonstrate the privacy leakage inherent in the original RFC 4033 design.

## Execution Procedure

### 1. Lab Initialisation and Zone Signing
The environment must be instantiated and the zone cryptographically signed prior to the attack:
```bash
cd zone-walk
docker compose up -d malicious-ns
docker compose exec malicious-ns /etc/nsd/sign_zone.sh
docker compose up -d attacker
```

### 2. Attack Execution (Zone Walking)
The attacker container executes the zone-walking protocol against the authoritative nameserver:
```bash
docker compose exec attacker ldns-zwalk attack.er @172.20.0.2
```

### 3. Metric Collection
The evaluation framework polls the output of `ldns-zwalk` and the system clock to measure enumeration completeness, walk latency, and discovery rate (records per second).

### 4. Teardown
```bash
docker compose down -v
```
