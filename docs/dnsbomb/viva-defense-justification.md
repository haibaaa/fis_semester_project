# Viva Defense Justification: DNSBOMB (CVE-2024-25617)

## Software Comparison: Why Unbound?
**Unbound 1.19.0** was chosen as the primary reflector because of its **high-performance query aggregation** and **fast-returning** response policy. While BIND9 also exhibits these behaviors, Unbound's modular design and clear configuration parameters for `resolver-query-timeout` and `edns-buffer-size` make it the ideal academic baseline for measuring the maximum theoretical Bandwidth Amplification Factor (BAF).

## Language Choice: Why Python/Scapy and Bash?
- **Python / Scapy:** Used for the `dnsbomb.py` attacker tool because it allows for **Raw Socket / IP Spoofing**. Standard DNS libraries or tools like `dig` cannot impersonate the target victim's source IP, which is a fundamental requirement of the "Reflection" phase of the attack.
- **Bash:** Used for the `target/monitor.sh` script to implement **minimal-overhead traffic analysis**. By using native shell tools (`tcpdump`, `awk`) inside the container, we ensure that the traffic measurement itself does not consume significant CPU resources, providing more accurate pulse magnitude data.

## The "Professor's Traps": Q&A

**1. "Why use an old version of Unbound?"**
*Response:* "Unbound 1.19.0 is used to establish the vulnerable baseline documented in the original IEEE S&P 2024 research. This allows us to empirically reproduce the 20,000x BAF claim before validating the effectiveness of the mitigations proposed in the paper."

**2. "Isn't IP Spoofing impossible on modern networks?"**
*Response:* "While BCP 38 (Ingress Filtering) has reduced the prevalence of spoofing, recent CAIDA data shows that nearly 20% of IPv4 ASes remain spoofable. In a security research context, we assume a capable adversary with access to these bulletproof hosting environments."

**3. "Why does query aggregation make the attack *better*?"**
*Response:* "Aggregation is meant to be a security feature against cache poisoning. However, it benefits the DNSBOMB attacker by reducing the load on their nameserver. Instead of responding to $N$ queries, the nameserver only needs to send 1 response to trigger $N$ outgoing pulses from the resolver."

**4. "Why use Docker instead of a Virtual Machine?"**
*Response:* "Docker provides **Kernel-level Resource Isolation**. VMs introduce a hypervisor layer that adds variable latency to packet processing. To accurately measure a pulse lasting only 50ms, we need the 'pure' networking stack that containerization provides."

**5. "How does the 'Response Fast-Returning' mechanism work?"**
*Response:* "It is a reliability strategy where the resolver forwards the response to the client immediately upon receipt from the upstream server. DNSBOMB turns this 'speed' feature into a 'concentration' vulnerability by releasing all responses simultaneously."

**6. "Can't you just block UDP port 53 to stop this?"**
*Response:* "No. Blocking port 53 would break the Domain Name System entirely. This attack is insidious precisely because it uses **standard, protocol-compliant traffic** that must be allowed for the Internet to function."

**7. "What is the most effective mitigation?"**
*Response:* "According to our simulation and the IEEE paper, the most effective defense is a **Slow-Return Policy** (Mitigation 4), where the resolver artificially staggers outgoing responses rather than sending them all at once."

**8. "Does this attack work over IPv6?"**
*Response:* "Yes. In fact, IPv6’s larger default MTU and fragmented packet handling (Extension Headers) can provide an even larger accumulation window, as documented in our 'Theoretical Analysis' file."
