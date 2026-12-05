# Architecture and methodology

```mermaid
flowchart LR
    User[Local browser] --> App[Streamlit app]
    App --> Circuits[Qiskit circuits]
    Circuits --> Aer[Aer CPU sampling]
    Circuits --> Exact[Statevector probabilities]
    App --> Crypto[Cryptography and pqcrypto]
    App --> Inventory[CSV validation]
    Inventory --> Model[Migration scoring]
    Model --> Report[Assessment CSV]
```

| Component | Responsibility |
| --- | --- |
| `app.py` | Navigation, validated controls, interactive charts, and report downloads |
| `quantumshield/quantum.py` | Circuit construction, bounded sampling, ideal probabilities, and toy order interpretation |
| `quantumshield/crypto_lab.py` | Ephemeral library calls, timed operations, public artifact sizes, and correctness controls |
| `quantumshield/readiness.py` | Inventory schema, scoring, and formula-safe CSV export |
| `tests/` | Unit and integration checks for the science, crypto, import/export, and Streamlit navigation |

## Quantum experiments

Aer samples ideal CPU statevector circuits. Qiskit's `Statevector` separately computes
ideal probabilities for the same readout wires. Sampling uses a user-specified seed.
Displayed outcomes follow Qiskit's high-to-low classical bit ordering. The histogram
groups the probability mass outside the 16 most probable displayed outcomes into Other.
Values below 10⁻¹² are treated as numerical roundoff.

The Shor examples use base 2, eight phase qubits, and work registers of four or five
qubits. Controlled modular multiplication is represented as a dense permutation matrix
embedded in a block-diagonal unitary. The work register starts at 1. An inverse QFT on
the phase register produces samples for classical rational approximation. Candidates
must pass a modular-power check, be minimal, and yield an even order and a nontrivial greatest
common divisor. Phases sharing factors with the true order can yield reduced
denominators and be rejected. The fixed cases have orders 4 and 6 respectively.
This implementation models textbook phase estimation directly and its dense gates bound
the simulation to the included examples. Near-term hardware noise and the cost of
fault-tolerant modular arithmetic are outside the simulation.

Grover's oracle phase-flips a single synthetic marked basis state. A diffusion operator
follows each oracle call, so the iteration count equals the oracle count. For a search
space of N elements, the ideal probability after k iterations is
`sin²((2k + 1) asin(1/√N))`. The classical reference is worst-case exhaustive search.
Query counts are algorithmic costs. The lab's classical simulation time does not
measure quantum runtime or hardware resources.

## Benchmark methodology

Each operation has one warm-up and 3–30 timed samples. The dashboard reports median
and percentile statistics in microseconds using a monotonic nanosecond clock.
Random key generation is timed where listed. AES-GCM encryption includes generation of
a fresh 96-bit nonce. Raw AES-GCM ciphertext includes the authentication tag.
Signing, verification, encapsulation, decapsulation, and decryption are timed separately.
Verification and decryption use the last generated artifact and key for each operation's
sample set. At small sample sizes, the 95th percentile is a descriptive statistic.
Hardware, implementation, encoding, and payload size affect comparisons.

X25519 and ML-KEM are compared as ways to establish a shared secret. X25519 needs a peer
public key exchange. ML-KEM sends an encapsulation ciphertext to the holder of the
decapsulation key. A modified ML-KEM ciphertext of the correct length triggers implicit
rejection and produces an unrelated secret. These primitives are exercised on their own.
Protocol authentication and negotiated hybrid configurations require their own deployment
and interoperability analysis.

## Readiness scoring

The inventory expects one row per asset, algorithm, and cryptographic use. Multiple uses
may share an asset name. Copy the [sample inventory](../data/sample_inventory.csv) for
the exact header. Inputs accept up to 500 rows and 128 KiB. Asset and owner fields
accept 1–100 printable characters. The two year fields accept integers from 0 to 50.

| Field | Accepted values |
| --- | --- |
| `algorithm` | RSA, ECDH, X25519, ECDSA, Ed25519, AES-128, AES-256, SHA-256, ML-KEM-768, ML-DSA-65, SLH-DSA, Unknown |
| `use` | Key establishment, Signature, Data encryption, Digest (compatible with algorithm) |
| `exposure` | Internal, Partner, Public |
| `criticality` | Low, Medium, High, Critical |
| `status` | Unplanned, Planned, Piloting, Deployed |
| `protection_years` | Remaining confidentiality lifetime for key establishment |
| `migration_years` | Estimated migration lead time |

Legacy key establishment uses planning margin = scenario horizon − protection lifetime
− migration lead time. This incorporates the cost of delaying protection for retained
ciphertext. For signatures, the margin is scenario horizon − migration lead time. This simplified
signature track does not model long-term validation of historical signatures.

| Score input | Contribution |
| --- | --- |
| Legacy baseline | 4 |
| Exposure | Internal 0, Partner 1, Public 2 |
| Criticality | Low 0, Medium 1, High 2, Critical 3 |
| Status | Unplanned 2, Planned 1, Piloting/Deployed 0 |
| Margin | 0 years or less adds 4, 1–3 years adds 2, 4 years or more adds 0 |

Scores of 11 or higher are Urgent, 8–10 are High, and lower scores are Plan. Unknown
algorithms enter Discover with a rank of 8 plus exposure and criticality. Standardized
PQ entries enter Validate and symmetric encryption and digest entries enter Monitor.
The latter two categories receive a score of zero. A legacy entry marked Deployed
still merits checking whether a classical path or fallback is negotiable. These weights
and thresholds are an educational policy defined by the lab.

## Local security boundaries

The app uses loopback by default, disables Streamlit usage statistics, and does not
require authentication for the local single-user workflow. Uploaded records are
processed in memory. The generated report escapes formula prefixes in free-text fields.
Keys are generated in memory, public artifact sizes are recorded, and private material
and shared secrets are never exported. The Docker image runs with a non-root user and
Compose removes Linux capabilities. Dependency resolution, container builds, and
vulnerability database queries use network access during setup or verification.
