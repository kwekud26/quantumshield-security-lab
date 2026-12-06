# QuantumShield completion report

Review date: December 6, 2026.

## Scope delivered

The lab includes CPU-only Qiskit Aer simulations, classical and FIPS 203–205
post-quantum benchmarks, an in-process hybrid exchange, and migration assessment for a
120-asset fictional organization. The Windows launcher, installation walkthrough,
architecture, and threat model are included in the repository.
[Installation](../README.md) · [Architecture](methodology.md) · [Threat model](threat-model.md)

## Browser checks and screenshots

Chrome 158.0.8127.108 loaded the local Streamlit application. Browser checks exercised
navigation, circuit choices, initial states, gate choices, rotation, measurement basis,
shots, seeds, Plotly legend toggles, both Shor cases, Grover target and iteration controls,
all three benchmark suites, the logarithmic toggle, and the CSV benchmark download.
Assessment checks exercised both filters, the horizon change, valid and invalid uploads,
upload removal, the sample download, and both assessment exports. Downloaded report rows
were checked against the on-screen scenario and the bundled inventory.
The detailed CSV escaped formula prefixes in a synthetic upload. A substitute for
the native OS save picker verified the same escaping in the table's built-in CSV.

The Windows launcher was also tested from a clean temporary copy. In headless test
mode, it created the environment, installed dependencies, and reached HTTP 200 in
69 seconds. A second launch reused that environment and reached HTTP 200 in 2 seconds.

| Dashboard | Actual Chrome screenshot |
| --- | --- |
| Overview | [Local lab overview](screenshots/01-overview.png) |
| Fundamentals | [Bell pair, circuit, distributions, and amplitudes](screenshots/02-fundamentals-bell.png) |
| Shor order finding | [N = 21, factors, phase distribution, and circuit](screenshots/03-shor.png) |
| Grover search | [Marked state, sampling, and iteration curve](screenshots/04-grover.png) |
| Classical benchmarks | [AES-256-GCM and SHA-256](screenshots/05-benchmarks-classical.png) |
| Key establishment | [X25519, ML-KEM-768, and the hybrid exchange](screenshots/06-benchmarks-hybrid.png) |
| Signatures | [RSA-PSS, Ed25519, ML-DSA, and SLH-DSA](screenshots/07-benchmarks-signatures.png) |
| Migration readiness | [120 assets, risk counts, prioritization, and downloads](screenshots/08-migration-readiness.png) |

## Enterprise assessment

| Hypothetical horizon | Urgent uses | Retention overlaps horizon | Migration window closing |
| --- | ---: | ---: | ---: |
| 10 years | 34 | 25 | 9 |
| 25 years | 9 | 0 | 4 |

The inventory contains 121 cryptographic uses across 120 distinct assets. At either
horizon, 10 uses require discovery. An overlap means intercepted traffic could still
be sensitive at that hypothetical date under the model assumptions.
[Sample inventory](../data/sample_inventory.csv) · [10-year assessment CSV](sample_assessment.csv)

## Measured benchmark results

These values came from the Chrome dashboard's CSV downloads. Each timed operation
used 20 samples after one warm-up, with a 16 KiB synthetic payload for encryption,
digest, and signature suites. The host was Windows x64 with an Intel Core i9-8950HK,
Python 3.14.2, Cryptography 51.0.1, and pqcrypto 1.0.0. The host ran other review
workload during testing. These figures describe this run and its tail latency.

| Operation | Median (µs) | p95 (µs) |
| --- | ---: | ---: |
| AES-256-GCM encrypt and generate nonce | 30.10 | 323.37 |
| X25519 derive peer secret | 87.80 | 92.10 |
| ML-KEM-768 encapsulate | 124.20 | 180.82 |
| Hybrid responder derive | 266.25 | 357.47 |
| Hybrid initiator finish | 261.95 | 542.53 |
| Ed25519 sign | 142.15 | 191.54 |
| ML-DSA-65 sign | 14,161.45 | 15,445.17 |
| SLH-DSA-SHA2-128f sign | 88,044.15 | 102,373.52 |

The hybrid initiator offer was 1,216 bytes and the responder offer was 1,120 bytes.
The two simulated peers derived matching keys, opened a synthetic confirmation
message, and rejected separate changes to the ML-KEM ciphertext and the X25519
responder share. The demo runs in one process and leaves TLS integration and
authentication to a real protocol implementation.
[All 24 measured operations](benchmark-results.csv)

## Automated verification

| Check | Result |
| --- | --- |
| Pytest on Windows CPython 3.11.18 and 3.14.2 | 38 passed on each |
| Statement coverage on Windows CPython 3.14.2 | 599 of 648, or 92.44% |
| Branch coverage on Windows CPython 3.14.2 | 117 of 142, or 82.39% |
| Combined statement and branch coverage | 90.63% |
| Ruff lint and formatting, Bandit, pip check | Passed |
| pip-audit | No known issues reported for the installed packages |
| Gitleaks | No leaks in existing history or the reviewed changes |

Coverage includes `app.py` and `quantumshield/`. Browser automation is separate
from the coverage numbers. [Hosted test and security workflow](https://github.com/kwekud26/quantumshield-security-lab/actions/workflows/ci.yml)

## Docker deployment

Docker Engine 29.10.1 and Compose 5.8.1 built and ran the lab. Port 8501 was already
occupied on the review host, so the smoke test used the configurable loopback port
18503. The health endpoint returned HTTP 200 with `ok`. The container ran Python
3.13.18 as UID 10001. Inside the container, 128 Bell shots yielded 64 instances of
each of `00` and `11`, and the hybrid exchange passed its key-confirmation and
tamper checks. The isolated Compose container and network were removed afterward.

## Publication and privacy

The repository owner approved public release. The Git history was updated to use
the owner's GitHub noreply identity for both authorship and committer metadata.
Gitleaks and a review of the tracked content and Git metadata ran before publication.
