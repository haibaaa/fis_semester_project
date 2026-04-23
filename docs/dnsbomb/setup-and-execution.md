# DNSBOMB: Setup and Execution

## Environmental Methodology

The DNSBOMB (CVE-2024-25617) empirical evaluation employs a containerised, isolated network topology leveraging Docker. The selection of OS-level virtualization over hypervisor-based Virtual Machines is a deliberate methodological choice: it ensures "Pure Resource Metrics" devoid of hypervisor scheduling jitter and overhead noise. The isolated `bridge` network (`172.30.0.0/24`) guarantees that external background traffic does not pollute the packet captures, enabling precise bandwidth and timing measurements.

## Component Architecture and Tooling Rationale

1. **Reflector (Unbound 1.19.0)**: Unbound was selected due to its modular architecture, allowing precise isolation of the validator and query aggregation mechanisms. Version 1.19.0 is utilised to establish a methodological baseline that accurately reproduces the vulnerability before patching. The resolver is configured with a 10-second timeout and an EDNS0 buffer size of 4,096 bytes to maximise the potential Time Concentration Efficiency (TCE) and Size Concentration Efficiency (SCE).
2. **Attacker (Debian Bookworm + Python/Scapy)**: We utilise Python with the Scapy library rather than standard DNS tools (e.g., `dig`). This is required because standard tools cannot perform raw packet manipulation—specifically, the IP source address spoofing required to direct the amplified burst toward the victim, nor can they generate precisely timed packet streams necessary for the accumulation phase.
3. **Delay Nameserver (Python Raw Sockets)**: A custom delay nameserver simulates an attacker-controlled authoritative server that intentionally holds responses until the Unbound timeout window nearly expires (~8.5 seconds), forcing the simultaneous release of aggregated queries.

## Execution Procedure

The execution of the DNSBOMB attack strictly follows the three-phase "Kamehameha" pattern:

### 1. Lab Initialisation
```bash
cd dnsbomb/dnsbomb-lab
docker compose up -d --build
```

### 2. Traffic Monitoring
Packet captures are initiated prior to the attack to ensure complete temporal coverage:
```bash
docker exec dnsbomb-target tcpdump -i eth0 -w /tmp/target_capture.pcap udp port 53 &
docker exec dnsbomb-attacker tcpdump -i eth0 -w /tmp/attacker_capture.pcap udp port 53 &
```

### 3. Attack Execution
The Python script orchestrates the accumulation phase by injecting 500 spoofed queries at a low rate (50 QPS):
```bash
docker exec dnsbomb-attacker python3 /usr/local/bin/dnsbomb.py --queries 500 --rate 50 --rounds 1
```

### 4. Teardown and Post-Processing
```bash
docker exec dnsbomb-target pkill tcpdump
docker exec dnsbomb-attacker pkill tcpdump
docker cp dnsbomb-target:/tmp/target_capture.pcap ./
docker compose down
```
