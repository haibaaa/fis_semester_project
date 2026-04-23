# Setup and Execution: DNSBOMB (CVE-2024-25617)

## Environment Logic
This lab uses **Docker** to provide a strictly air-gapped network bridge (`dnsbomb-net`) for safe pulsing DoS simulation. Docker's **kernel-level resource isolation** is essential for measuring the "Pulse Magnitude"—ensuring that the high-volume burst observed at the target is a product of Unbound's packet concentration, not of hypervisor scheduling overhead.

## Tooling Choice
- **Unbound 1.19.0:** Chosen as the reflector because it is documented in `/papers/dnsbomb_paper.md` as reaching a theoretical BAF of 40,960x. Unbound's modularity allows us to isolate the "Query Aggregation" and "Response Fast-Returning" mechanisms.
- **Python / Scapy:** The attacker tool (`dnsbomb.py`) uses Scapy for **Raw Packet Manipulation**. This is a methodological requirement; standard tools like `dig` cannot perform the source IP spoofing or the precise millisecond-level timing needed to synchronize the pulse.

## Setup and Execution Commands

### 1. Build the Lab
Navigate to the `dnsbomb-lab` directory and build the images:
```bash
cd fis_semester_project/dnsbomb/dnsbomb-lab
docker compose build --no-cache
```

### 2. Start the Environment
Deploy the attacker, reflector, and target containers:
```bash
docker compose up -d
```

### 3. Start the Target Monitor
In a separate terminal, watch for the pulse burst on the target victim:
```bash
docker exec -it dnsbomb-target tcpdump -i eth0 -n udp port 53 -q
```

### 4. Execute the DNSBOMB Attack
Launch the attack script from the attacker container. This example sends 300 queries to accumulate a pulse:
```bash
docker exec -it dnsbomb-attacker python3 /usr/local/bin/dnsbomb.py --queries 300 --rate 30 --edns0 4096 --rounds 1
```

**Expected Result:**
During the "Ka-me" (Accumulate) phase, the attacker sends low-rate traffic (~19 Kb/s). In the "HA!!!" (Concentrate) phase, the target container will see a sudden, high-magnitude burst of packets (approaching 200 Mb/s in this configuration) arriving within a ~50ms window.
