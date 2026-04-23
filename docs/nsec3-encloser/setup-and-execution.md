# Setup and Execution: NSEC3-Encloser (CVE-2023-50868)

## Environment Logic
The simulation leverages **Docker** to ensure **pure resource metrics**. By containerizing the victim resolver and authoritative nameserver, we eliminate the hypervisor jitter and CPU scheduling noise associated with traditional VMs. This is critical for measuring the CPU exhaustion effect of the NSEC3-encloser attack, as even minor external interference could skew the instruction count results.

## Tooling Choice
- **Unbound 1.17.1:** Selected as the target resolver due to its **modular architecture**. Unlike monolithic resolvers, Unbound's design allows for the isolation of the `validator` component, making it easier to observe how NSEC3 proof verification directly impacts CPU load.
- **Python / dnspython:** The attacker script (`attack.py`) is written in Python using the `dnspython` library. This combination was chosen for its high-level abstraction of DNS queries, allowing for rapid, asynchronous delivery of the 500+ QPS required to saturate the resolver's CPU.

## Setup and Execution Commands

### 1. Build the Lab
Navigate to the `nsec3-lab` directory:
```bash
cd fis_semester_project/nsec3-lab
docker compose build
```

### 2. Start the Malicious Nameserver
Launch the nameserver first to allow it to initialize:
```bash
docker compose up -d malicious-ns
```

### 3. Sign the Zone with Attack Parameters
Execute the signing script inside the nameserver container. This generates the 150-iteration SHA-1 NSEC3 chain:
```bash
docker compose exec malicious-ns /etc/nsd/sign_zone.sh
```

### 4. Start the Victim Resolver and Attacker
Deploy the remaining services:
```bash
docker compose up -d victim-resolver attacker
```

### 5. Execute the Encloser Attack
Run the asynchronous attack script. The `--rate 500` flag ensures the resolver is flooded with complex non-existence proofs:
```bash
docker compose exec attacker python3 /usr/local/bin/attack.py --rate 500 --duration 60
```

**Expected Result:**
The `victim-resolver` container will show a significant spike in CPU utilization (approaching 100% of a single core) as it verifies the computationally expensive NSEC3 closest-encloser proofs.
