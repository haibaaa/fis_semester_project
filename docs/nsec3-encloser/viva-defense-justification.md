# NSEC3-Encloser: Viva Defense Justification

## Architectural and Methodological Defenses

**Why Unbound instead of BIND9?**
*Methodological Baseline Justification:* Unbound was selected due to its highly modular architecture, which isolates the cryptographic validation pipeline. This allows us to attribute the observed CPU spikes exclusively to the NSEC3 hashing routines (CVE-2023-50868) rather than general network I/O or threading overhead.

**Why Bash for Zone Signing?**
*Infrastructure-as-Code Reproducibility:* The `sign_zone.sh` script is utilised over manual tooling to enforce *Parametric Reproducibility*. It guarantees that the NSEC3 iteration count (150) and cryptographic salt are deterministically applied to the zone upon every container instantiation, eliminating configuration drift.

## The "Professor's Traps" (Anticipated Academic Inquisition)

**1. Q: "RFC 9276 recommends exactly 0 additional iterations for NSEC3. Why did you use 150? Aren't you just misconfiguring the server to create a vulnerability?"**
*A:* "We are operating under the historical specifications of RFC 5155, which permitted iterations up to 150 for 1024-bit keys. The attack demonstrates that backward compatibility with older RFCs creates systemic vulnerabilities in modern resolvers. We did not misconfigure the server; we weaponised protocol compliance."

**2. Q: "Your CPU spike reached 144% utilisation. How is that possible on a single core?"**
*A:* "This reflects the Docker scheduler allocating burstable cycles across logical threads. The fact that the container aggressively consumed multiple cores to process a mere 500 QPS further validates the severe computational asymmetry of the NSEC3 hashing requirement."

**3. Q: "Why measure legitimate query loss instead of just overall throughput?"**
*A:* "Because throughput is an infrastructure metric, whereas Legitimate Query Loss represents the actual *Impact on User Experience*. The attack's goal is Denial of Service; proving a 30% drop rate for benign traffic definitively operationalises that impact."

**4. Q: "You used Unbound 1.17.1, which is outdated. Does this research have any relevance today?"**
*A:* "Absolutely. Methodological determinism requires establishing a vulnerable baseline. Unbound 1.17.1 lacks the CVE-2023-50868 patches (which hard-cap NSEC3 hash allocations). By proving the exact mathematics of the exhaustion on an unpatched system, we provide the quantitative foundation necessary to audit whether modern patches actually resolve the core architectural flaw."

**5. Q: "Why is the attack asymmetric? Doesn't the authoritative nameserver have to compute the hashes too?"**
*A:* "No. This is the crux of the vulnerability. The authoritative nameserver computes the hashes *once* when the zone is signed offline via `sign_zone.sh`. During the attack, it simply serves pre-computed static records. The recursive resolver, however, must compute the hashes dynamically upon every receipt to validate the proof."
