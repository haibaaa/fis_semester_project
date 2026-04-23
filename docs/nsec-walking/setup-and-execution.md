# Setup and Execution: NSEC Zone Walking

## Environment Logic
This simulation utilizes **Docker** for orchestration, chosen specifically for its ability to provide **OS-level virtualization** and **kernel-level resource isolation**. Unlike traditional Virtual Machines (VMs), which introduce hypervisor jitter and significant memory overhead, Docker ensures that the observed DNSSEC validation behaviors and network timings are a result of the protocol implementation itself, not the virtualization layer. This provides a "pure" environment for measuring information leakage.

## Tooling Choice
- **NSD (Name Server Daemon):** Used as the authoritative nameserver (`malicious-ns`). NSD is chosen for its focus on high-performance, RFC-compliant authoritative service, providing a stable baseline for DNSSEC signing.
- **ldns-utils / drill:** The attacker container uses `ldns-zwalk` (a utility from the `ldns` library). `ldns` is preferred over standard `dig` because it provides specific programmatic interfaces for traversing the NSEC linked-list structure, which is the core of the walk.

## Setup and Execution Commands

### 1. Build the Lab
Navigate to the `zone-walk` directory and build the images:
```bash
cd fis_semester_project/zone-walk
docker compose build
```

### 2. Start the Environment
Deploy the authoritative nameserver and the attacker utility:
```bash
docker compose up -d
```

### 3. Verify Signing
Check the logs to ensure the zone `attack.er` was signed with NSEC:
```bash
docker compose logs malicious-ns
```

### 4. Execute the Zone Walk
Run the automated walking tool from the attacker container:
```bash
docker compose exec attacker ldns-zwalk @malicious-ns attack.er
```

**Expected Output:**
The tool will enumerate internal records such as `admin.attack.er.`, `api.attack.er.`, and `vpn.attack.er.`, demonstrating the accidental transparency of the NSEC chain.
