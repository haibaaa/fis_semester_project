# Linux Setup And Run Guide

## Prerequisites

- Linux host with Docker Engine installed
- Docker Compose v2 available as `docker compose`
- Git installed

## 1. Open the Project

```bash
cd /path/to/dnssec-nsec-zone-walking-lab
```

## 2. Build the Containers

```bash
docker compose build
```

## 3. Start the Lab

```bash
docker compose up -d
```

## 4. Check That the Services Are Running

```bash
docker compose ps
docker compose logs malicious-ns
```

You should see log lines indicating:

- `Zone fully signed`
- `DNSSEC signing completed for attack.er`
- `nsd started`

## 5. Run the DNSSEC Verification Query

```bash
docker compose exec attacker drill -D @malicious-ns attack.er SOA
```

What to look for:

- `SOA` record in the answer section
- `RRSIG` records showing the zone is DNSSEC-signed

## 6. Run the Zone Walk

```bash
docker compose exec attacker ldns-zwalk @malicious-ns attack.er
```

What to look for:

- Enumerated names such as `admin.attack.er.`, `api.attack.er.`, `mail.attack.er.`, `vpn.attack.er.`
- `NSEC` in the output, confirming classic NSEC-based walking

## 7. See the Results

### Live results

Use these commands:

```bash
docker compose logs malicious-ns
docker compose exec attacker drill -D @malicious-ns attack.er SOA
docker compose exec attacker ldns-zwalk @malicious-ns attack.er
```

### Saved results already in the repository

Use these files:

```bash
cat verification/build.txt
cat verification/compose-ps.txt
cat verification/drill-soa.txt
cat verification/zwalk.txt
```

If present in your checkout, you can also inspect:

```bash
cat verification/ns-logs.txt
cat verification/drill.txt
```

## 8. Stop the Lab

```bash
docker compose down
```

## 9. Clean the Environment

```bash
docker compose down --rmi local --volumes --remove-orphans
```
