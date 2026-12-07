# Threat model and security assumptions

QuantumShield supports local learning, an anonymous synthetic-data demo, and controlled planning exercises. Its assets
are application availability, inventory confidentiality, report integrity, and the
ephemeral keys used during cryptographic experiments.

| Boundary | Threat | Control and remaining risk |
| --- | --- | --- |
| Browser to local Streamlit server | Unauthorized users or websites try to access a shared instance | Default loopback binding, Streamlit request protections, and the Compose loopback port mapping. The local account and browser are trusted. A shared deployment needs authentication, HTTPS, access controls, and a review of Streamlit settings. |
| Browser to the public demo | Submission of private inventory or competition for shared compute | In public mode, the app uses only the bundled fictional inventory, disables inventory uploads, and allows one active simulation or benchmark per process. Benchmark attempts are spaced per browser session. Anonymous traffic can still exhaust shared capacity. [Public demo controls](public-demo.md) |
| CSV upload to assessment | Malformed, oversized, or misleading records | Strict UTF-8 CSV schema, allowed values, a 128 KiB parser limit, a 500-row cap, and duplicate detection. The assessment still depends on the quality of the inventory and its assumptions. |
| Assessment to download | A spreadsheet interprets a user-provided value as a formula | Formula-prefix escaping applies to free text in the detailed report and the interactive table's download. Treat exported files as potentially sensitive when an uploaded inventory contains internal names. |
| Report generation and delivery | User text is interpreted as document markup, report data crosses sessions, or repeated generation consumes compute | PDF text is escaped and Word text is serialized as OOXML text. The app keeps one active report in session state, uses randomized file identifiers, and bounds size and public render frequency. Treat Streamlit download URLs as private while active. Use the loopback deployment for real inventories. [Reporting limits](reporting.md#privacy-and-limits) |
| Browser inputs to compute | Resource exhaustion via larger circuits or benchmark runs | Bounded shots, circuit size, workload and sample count. The single-user app has no rate limiting or enforced resource quotas. |
| Crypto calls to displayed results | Accidental exposure of keys or secrets | The app emits timings, sizes, and check outcomes. Generated secrets stay in process memory and Python provides no guaranteed zeroization or isolation from local process inspection. |
| Source and dependency supply chain | Leaked credentials, vulnerable packages, or malicious code | Ruff, Bandit, pip-audit, Gitleaks, container checks, and dependency update configuration. These checks provide point-in-time evidence and do not establish the security of transitive dependencies. |

## Adversary and time horizon

Harvest-now-decrypt-later assumes an adversary can record traffic protected by legacy
public-key establishment and later obtain sufficient quantum capability while the
plaintext remains sensitive. The app has no visibility into actual traffic,
collection capability, certificates, or fallback behavior. The horizon is an analyst
input. The planning model does not estimate a calendar date for quantum capability
or a probability of compromise. Signature risk is a separate migration concern.
[NIST IR 8547](https://csrc.nist.gov/pubs/ir/8547/final)

## Limits of the evidence

- Quantum results use ideal circuits and classical statevector sampling. They do
  not model device noise, error correction overhead, or a feasible attack on real RSA.
- The hybrid demonstration assumes two honest local peers and a fixed public
  transcript structure. It has no TLS wire protocol, authentication, downgrade
  protection, or formal validation. Its tamper checks test local key confirmation.
- Benchmark results are wall-clock measurements on one computer. The suites
  compare sizes and timing within a role, with differing security levels and encodings.
- The inventory model uses lab-defined weights. Validate findings with protocol
  configuration, retention policy, vendor support, and a migration rollback plan.
