# Theory to Simulation Link: NSEC3-Encloser (CVE-2023-50868)

## Variable Mapping
The attack parameters analyzed in `/papers/nsec3_attack_paper.md` are directly mapped to the `malicious-ns/sign_zone.sh` script to maximize exploit efficacy:
- **Hash Iterations:** The paper identifies that higher iteration counts significantly increase induced workload. The script sets `-t 150`, which is the maximum limit recommended by RFC 5155 and observed by many resolvers (including Unbound).
- **Salt Value:** The paper experimentally observes that using salt results in a more effective attack. The script implements `SALT=$(openssl rand -hex 16)`, providing the additional input block needed to increase SHA-1 computation time.
- **Deep Label Nesting:** To maximize the number of hashes the resolver must compute, the attacker script (`attack.py`) utilizes a deeply nested sub-domain structure (`num_labels: 113`), ensuring the resolver must iteratively "slice" labels and re-hash to find the closest encloser.

## Scaling Argument
In our isolated Docker lab, a single attacker core sending 500 QPS is sufficient to reach nearly 100% CPU utilization on the Unbound resolver. While this results in minor packet loss in a local bridge network, the real-world impact on Top-Level Domain (TLD) scale infrastructure is severe.
- Large recursive resolvers handling millions of legitimate requests can be effectively blinded by a moderate volume of these "expensive" queries. 
- As documented in the paper, at a rate of 150 malicious records per second, legitimate request loss rates can vary between 2.7% and 30%. In a production ISP environment, this translates to thousands of users experiencing DNS resolution failures.

## Parameter Choice: Why 150 Iterations?
The choice of **150 iterations** is a deliberate methodological decision to test the **Baseline of Protocol Compliance**.
- Most modern resolvers (BIND, Unbound, PowerDNS) have implemented a hard limit of 150 iterations to mitigate this specific CVE.
- By configuring our simulation at this exact limit, we demonstrate that even with "safe" protocol-compliant parameters, the computational cost of NSEC3 proof verification remains high enough to facilitate a Denial of Service.
