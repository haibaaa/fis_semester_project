# DNSSEC NSEC Zone Walking Lab

## Introduction

This project is a Windows-compatible DNSSEC lab designed for Docker Desktop, WSL2, and VS Code workflows. It provisions an intentionally vulnerable authoritative DNS setup that signs a zone with classic NSEC records, then demonstrates how an attacker can enumerate the zone contents with `ldns-zwalk`.

The lab is built to run cleanly inside a WSL-backed Docker Desktop environment without privileged Linux assumptions. All shell-facing assets use LF line endings, the service topology is containerized, and the resulting repository includes verification artifacts that show the build, startup, DNSSEC validation, and successful zone walk.

## Architecture

The lab contains two services connected through a dedicated Docker bridge network:

- `malicious-ns`: An authoritative NSD nameserver hosting the `attack.er` zone.
- `attacker`: A Debian-based utility container with `drill`, `ldns-walk`, and a compatibility wrapper exposed as `ldns-zwalk`.

### Service Roles

- `malicious-ns`
  - Builds from `malicious-ns/Dockerfile`
  - Loads the unsigned zone from `malicious-ns/attack.er.zone`
  - Signs the zone at container start with `malicious-ns/sign_zone.sh`
  - Publishes the signed zone through NSD on port `53`
  - Exposes DNS locally through `127.0.0.1:1053`

- `attacker`
  - Builds from `attacker/Dockerfile`
  - Waits until the nameserver is healthy
  - Executes DNS queries and the automated zone walk against `malicious-ns`

### Network Layout

- Docker network: `labnet`
- `malicious-ns`: `172.28.0.53`
- `attacker`: `172.28.0.99`
- Local host mapping:
  - `127.0.0.1:1053/udp`
  - `127.0.0.1:1053/tcp`

### Repository Layout

```text
.
├── docker-compose.yml
├── attacker/
│   ├── Dockerfile
│   └── ldns-zwalk
├── malicious-ns/
│   ├── Dockerfile
│   ├── nsd.conf
│   ├── attack.er.zone
│   └── sign_zone.sh
└── verification/
    ├── build.txt
    ├── compose-ps.txt
    ├── drill-soa.txt
    └── zwalk.txt
```

## Setup Instructions

### Prerequisites

- Windows 10 or Windows 11
- Docker Desktop installed
- Docker Desktop configured to use the WSL2 backend
- Ubuntu or another Linux distribution running in WSL2
- Git installed and configured
- VS Code optional, but compatible with this repo layout

### Clone or Open the Project

Use the project from inside WSL so paths, line endings, and Docker Desktop integration stay consistent.

```bash
cd "/mnt/c/Users/PRAKHAR TRIPATHI/dnssec-nsec-zone-walking-lab"
git status
```

### Build the Lab

```bash
docker compose build
```

### Start the Lab

```bash
docker compose up -d
```

### Confirm Container Health

```bash
docker compose ps
docker compose logs malicious-ns
```

The nameserver is ready when the logs show that the zone was fully signed and NSD started successfully.

## Attack Demonstration

The zone is intentionally signed with NSEC, which reveals authenticated name ordering. That allows a hostile client to walk the namespace and enumerate records that were never explicitly disclosed through normal queries.

### Step 1: Query the Signed Zone

```bash
docker compose exec attacker drill -D @malicious-ns attack.er SOA
```

Expected result:

- The response contains the `SOA` record.
- The response includes `RRSIG` records, proving DNSSEC signing is active.

### Step 2: Walk the Zone

```bash
docker compose exec attacker ldns-zwalk @malicious-ns attack.er
```

Expected result:

- The output enumerates hostnames such as:
  - `admin.attack.er.`
  - `api.attack.er.`
  - `backup.attack.er.`
  - `git.attack.er.`
  - `mail.attack.er.`
  - `portal.attack.er.`
  - `vpn.attack.er.`

This demonstrates that authenticated denial of existence via NSEC can expose internal naming structure.

## Verification Steps

The repository already includes verification artifacts from a successful execution.

### Inspect Recorded Verification Files

```bash
ls -la verification
cat verification/build.txt
cat verification/compose-ps.txt
cat verification/drill-soa.txt
cat verification/zwalk.txt
```

### Re-run Live Verification

```bash
docker compose exec attacker drill -D @malicious-ns attack.er SOA
docker compose exec attacker ldns-zwalk @malicious-ns attack.er
```

### Confirm DNSSEC Signing from Logs

```bash
docker compose logs malicious-ns
```

Look for lines similar to:

- `Zone fully signed`
- `DNSSEC signing completed for attack.er`
- `nsd started`

## Security Implications

Using DNSSEC with classic NSEC protects integrity, but it also makes authenticated denial responses enumerable. In practice, this can leak:

- Internal host naming conventions
- Administrative endpoints
- Development and staging systems
- Backup or infrastructure labels
- Service discovery patterns that were not meant to be public

This matters because attackers can use the zone contents to:

- Prioritize phishing or credential attacks against admin systems
- Target management interfaces and VPN endpoints
- Map internal environment structure before further reconnaissance
- Identify shadow infrastructure such as `dev`, `staging`, or `backup`

The lab intentionally exposes this weakness so the behavior is visible and reproducible.

## Mitigation Using NSEC3

NSEC3 reduces straightforward zone walking by hashing owner names in denial-of-existence records instead of disclosing the next plaintext label directly. It does not make enumeration impossible in every scenario, but it significantly raises the effort compared with classic NSEC.

### Practical Mitigation Guidance

- Prefer NSEC3 for signed public zones where label disclosure matters.
- Use strong iteration and salt settings appropriate to your operational environment.
- Avoid leaking sensitive naming patterns in publicly delegated zones even when NSEC3 is enabled.
- Split highly sensitive internal names into private DNS where possible.
- Audit published zone data as if it may eventually become enumerable.

### Adapting This Lab to NSEC3

To evolve this lab toward NSEC3:

- Replace the current signing flow in `malicious-ns/sign_zone.sh`
- Use `dnssec-signzone` with NSEC3 parameters
- Rebuild the containers
- Re-run the verification commands
- Compare `ldns-zwalk` behavior against the NSEC-backed baseline

## Run and Cleanup

### Run the Lab Again

```bash
docker compose up -d --build
```

### Stop the Containers

```bash
docker compose down
```

### Clean the Environment

```bash
docker compose down --rmi local --volumes --remove-orphans
```
