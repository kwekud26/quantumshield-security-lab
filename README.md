# QuantumShield

**Quantum Computing and Post-Quantum Cryptography Security Lab**

QuantumShield is a local Streamlit lab for exploring quantum circuits, benchmarking
classical and standardized post-quantum primitives, and prioritizing a cryptographic
migration. It uses IBM Qiskit and Aer on your CPU. Once dependencies are installed, the
application runs offline with synthetic inputs, ephemeral keys, and no cloud credentials.

## Run locally

Use 64-bit CPython 3.11–3.14 on Windows x86-64, Linux with glibc 2.34 or newer, or a
supported macOS build. Run these commands from the repository directory.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

On macOS or Linux, use `.venv/bin/python` in the last two commands. Open
[http://127.0.0.1:8501](http://127.0.0.1:8501).

Docker Compose provides the same application in a Python 3.13 container. It runs as a
non-root user and publishes the app on the loopback interface.

```sh
docker compose up --build
docker compose down
```

## Five-minute portfolio walkthrough

| Lab | What to run | What to look for |
| --- | --- | --- |
| Fundamentals | Prepare a Bell pair. Try a single qubit in the plus state with a Z gate and switch the measurement basis to X. | Bell outcomes are 00 and 11. Z maps the plus state to the minus state, which yields 1 in the X-basis readout. |
| Quantum algorithms | Run Shor with 21, then run Grover on three qubits with the marked index 5 and compare zero, two, and five iterations. | Order 6 yields factors 3 and 7. Grover's ideal target probability moves from 12.5% at zero iterations to about 94.5% at two, then falls as the circuit overshoots. |
| Cryptography benchmarks | Run the key establishment and digital signature suites. | Compare latency and public artifact sizes. ML-KEM-768 emits a 1,088-byte ciphertext. ML-DSA-65 and SLH-DSA-SHA2-128f emit 3,309-byte and 17,088-byte signatures. |
| Migration readiness | Open the fictional inventory and compare 10- and 25-year scenarios. Export the 10-year report. | Urgent entries drop from two to one. A public API retains urgency because of its criticality, public exposure, and unplanned migration. |

[Sample migration report](docs/sample_assessment.csv) · [Architecture and methodology](docs/methodology.md)

![Actual lab output showing Bell-state measurement, Shor phase peaks for 21, and Grover's iteration curve](docs/simulation-results.png)

The sampled values above use 1,024 Aer shots and seed 42.

## Engineering scope

- **Quantum fundamentals.** Adjustable initial states, shots, seeds, X/Z measurement,
  Hadamard, Pauli X/Y/Z, Ry, CNOT and Bell circuits. Matplotlib renders the circuits, and
  Plotly compares ideal probabilities with sampled frequencies.
- **Quantum algorithms.** Two fixed Shor order-finding cases with phase estimation and
  classical post-processing. Grover uses a single synthetic match in a 4–32 item search
  space with an ideal iteration curve and observed measurements.
- **Cryptography.** Python Cryptography provides AES-256-GCM, X25519, RSA-PSS, and
  Ed25519. Python's standard library provides SHA-256. `pqcrypto` implements ML-KEM-768,
  ML-DSA-65, and SLH-DSA-SHA2-128f. Each suite reports the median and 95th percentile
  and verifies round trips, signature checks, or tamper behavior.
- **Readiness.** A bounded UTF-8 inventory flows through schema validation, risk
  prioritization, and CSV export. The planning model accounts for protection lifetime,
  migration lead time, exposure, criticality, and transition status.

The simulation uses ideal gates and deliberately small problem sizes. Results demonstrate
cryptographic principles and migration trade-offs. They establish no attack capability
against production systems. The assessment horizon is a scenario parameter and can support
prioritization discussions alongside an organization's own policy and vendor evidence.

## Quality checks

Run the following in the activated project virtual environment.

```sh
python -m pip install --upgrade "pip>=26.2"
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q
ruff check .
ruff format --check .
bandit -r quantumshield app.py
pip-audit --strict --progress-spinner off
gitleaks git . --redact
```

GitHub Actions runs the test suite on Python 3.11, 3.13, and 3.14. It also checks formatting,
code security, dependencies, Git history, and the Compose health endpoint. Local scans of
uncommitted work can use `gitleaks dir . --redact` from a clean copy of the project.

## References

- [IBM Qiskit documentation](https://quantum.cloud.ibm.com/docs/en/api/qiskit)
- [Qiskit Aer simulator](https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.AerSimulator.html)
- [Python Cryptography documentation](https://cryptography.io/en/latest/)
- [pqcrypto Python package and supported primitives](https://pypi.org/project/pqcrypto/)
- [FIPS 203, ML-KEM](https://csrc.nist.gov/pubs/fips/203/final)
- [FIPS 204, ML-DSA](https://csrc.nist.gov/pubs/fips/204/final)
- [FIPS 205, SLH-DSA](https://csrc.nist.gov/pubs/fips/205/final)
- [NIST IR 8547, Transition to Post-Quantum Cryptography Standards](https://csrc.nist.gov/pubs/ir/8547/final)
