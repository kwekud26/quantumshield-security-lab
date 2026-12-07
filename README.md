# QuantumShield

**Quantum Computing and Post-Quantum Cryptography Security Lab**

[![Launch Live Demo](https://img.shields.io/badge/Launch%20Live%20Demo-0F766E?style=for-the-badge)](https://quantumshield-security-lab.streamlit.app/)

[![Test and security checks](https://github.com/kwekud26/quantumshield-security-lab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kwekud26/quantumshield-security-lab/actions/workflows/ci.yml)

**v1.2.0 · Enterprise Reporting & Public Demo Release**

[Changelog](CHANGELOG.md) · [GitHub releases](https://github.com/kwekud26/quantumshield-security-lab/releases)

QuantumShield is an interactive Streamlit lab for exploring quantum circuits, benchmarking
classical and standardized post-quantum primitives, and prioritizing a cryptographic
migration. It uses IBM Qiskit and Aer for CPU simulation. The local installation also
runs offline with synthetic inputs, ephemeral keys, and no cloud credentials.

The workspace includes **nine interactive sections**, **eight report types**, and
**four export formats**. The automated suite has **77 passing tests**.

## Live Demo

[Open QuantumShield in your browser](https://quantumshield-security-lab.streamlit.app/)
on Streamlit Community Cloud. No software installation or sign-in is required. On
**Executive Overview**, choose **Start guided demo** for a five-step walkthrough, or
use the sidebar to explore independently.

The demo uses a fictional inventory of 120 assets and 121 cryptographic uses. Inventory
uploads are disabled in the hosted profile. The first visit after inactivity can take
longer while the app wakes up.
[Hosting details, public-mode controls, and screenshots](docs/public-demo.md)

## Reporting

From **Executive Overview**, choose **Download Comprehensive Security Report** to
open the report builder. **Reports** opens with **Executive Security Assessment**
selected for a new session. PDF is the default. Choose Word for editing, or CSV
and JSON for data analysis. Select the sections you want, review the preview,
then generate and download the file. Run the labs first to include their evidence
from your current browser session.

Contextual report shortcuts carry the current dashboard filters into Reports.
Use **Export raw data** controls on the assessment, roadmap, and benchmark pages
for flat CSV tables or JSON records.

[Sample PDF](docs/reports/sample-comprehensive-report.pdf) ·
[Sample Word report](docs/reports/sample-comprehensive-report.docx) ·
[Report types and export limits](docs/reporting.md)

![QuantumShield Reports with the report type, file format, optional organization and title, section selection, and preview controls](docs/reports/report-builder.png)

## Run on Windows

1. Install [64-bit Python](https://www.python.org/downloads/windows/) 3.11–3.14.
   Keep the Python launcher enabled during setup.
2. Download or clone the repository and open its folder in File Explorer. If you
   downloaded a ZIP, extract it first.
3. Double-click **Start-QuantumShield.cmd**. The first run creates a Python environment
   in the project folder and downloads the dependencies. Keep the command window open.
4. If a browser tab does not open, use the local URL printed in the command window.
   The usual address is [http://127.0.0.1:8501](http://127.0.0.1:8501). Press **Ctrl+C**
   in the command window to stop the lab.

## Run from a terminal

Use 64-bit CPython 3.11–3.14 on Windows x86-64, Linux with glibc 2.34 or newer, or a
supported macOS build. Run these commands from the repository directory.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade "pip>=26.2"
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

If that port is already in use, set `$env:QUANTUMSHIELD_PORT = "18501"` in PowerShell
before starting Compose, then open the new port in your browser. In a POSIX shell,
use `QUANTUMSHIELD_PORT=18501 docker compose up --build`.

## Five-minute portfolio walkthrough

Start in **Executive Overview** and select **Start guided demo**. The five-step tour
walks through a Bell pair, the quantum algorithms, hybrid key establishment, a risk
scenario, and report downloads. The synthetic inventory is ready when you open the app.

| Lab | What to run | What to look for |
| --- | --- | --- |
| Quantum Computing Lab | Prepare a Bell pair. Try a single qubit in the plus state with a Z gate and switch the measurement basis to X. | Bell outcomes are 00 and 11. Z maps the plus state to the minus state, which yields 1 in the X-basis readout. |
| Quantum Algorithms | Run Shor with 21, then run Grover on three qubits with the marked index 5 and compare zero, two, and five iterations. | Order 6 yields factors 3 and 7. Grover's ideal target probability moves from 12.5% at zero iterations to about 94.5% at two, then falls as the circuit overshoots. |
| Hybrid Key Establishment | Select **Run hybrid exchange**, then open **Cryptography Benchmarks** to compare the timing with the standalone methods. | The peers derived matching keys. Hybrid public shares total 1,216 bytes for the initiator and 1,120 bytes for the responder. |
| Enterprise Risk Assessment | Start at 10 years. Filter for **Retention overlaps horizon**, then move the slider to 25 years. Open the **Migration Roadmap** to review owner queues. | The synthetic inventory has 120 assets across 121 uses. Urgent uses move from 34 to 9 and retention overlaps from 25 to 0. |

[UI/UX audit and before-and-after screenshots](docs/ui-review.md) · [v1.0.0 verification report](docs/completion-report.md) · [Sample migration report](docs/sample_assessment.csv) · [Architecture and methodology](docs/methodology.md) · [Threat model](docs/threat-model.md)

![QuantumShield v1.2.0 executive overview with five assessment metrics, algorithm distribution, and a migration-priority heatmap](docs/screenshots/v1.2.0-overview.png)

The [quantum results figure](docs/simulation-results.png) compares Bell-state measurements,
Shor phase peaks, and Grover's iteration curve. Its sampled values use 1,024 Aer shots and seed 42.

## Engineering scope

- **Quantum fundamentals.** Adjustable initial states, shots, seeds, X/Z measurement,
  Hadamard, Pauli X/Y/Z, Ry, CNOT and Bell circuits. Matplotlib renders the circuits, and
  Plotly compares ideal probabilities with sampled frequencies.
- **Quantum algorithms.** Two fixed Shor order-finding cases with phase estimation and
  classical post-processing. Grover uses a single synthetic match in a 4–32 item search
  space with an ideal iteration curve and observed measurements.
- **Cryptography.** Python Cryptography provides AES-256-GCM, X25519, RSA-PSS, and
  Ed25519. Python's standard library provides SHA-256. `pqcrypto` implements ML-KEM-768,
  ML-DSA-65, and SLH-DSA-SHA2-128f. The hybrid demonstration derives a matching key
  on two simulated peers using X25519 and ML-KEM-768. Each suite reports the median and 95th percentile
  and verifies round trips, signature checks, or tamper behavior.
- **Readiness.** A bounded UTF-8 inventory flows through schema validation, risk
  prioritization, migration planning, and PDF, Word, CSV, and JSON exports. The
  planning model uses protection lifetime, migration lead time, exposure, criticality,
  and transition status.

## Educational scope and limitations

- The CPU simulator runs ideal gates on small circuits. It omits quantum hardware noise
  and the resources required to attack production cryptography.
- Benchmark timings describe the runtime that executed the test. The hybrid exchange
  demonstrates key confirmation between simulated peers and omits network authentication.
- Risk scores, roadmaps, and reports use hypothetical horizons and declared inventory.
  They support educational analysis and planning. Production decisions require validation
  against deployment records, vendor support, and retention obligations.
- The hosted demo limits workloads and uses synthetic data. PDF and Word show excerpts
  from long tables. CSV and JSON include all rows in their selected scope.

[Threat model and assumptions](docs/threat-model.md) · [Assessment methodology](docs/methodology.md)

## Quality checks

Run the following in the activated project virtual environment.

```sh
python -m pip install --upgrade "pip>=26.2"
python -m pip install -r requirements-dev.txt
python -m pip check
python -m pytest -q --cov=app --cov=quantumshield --cov-branch --cov-report=term-missing
ruff check .
ruff format --check .
bandit -r quantumshield app.py public_demo.py
pip-audit --strict --progress-spinner off
gitleaks git . --redact
```

GitHub Actions runs all 77 tests on Python 3.11, 3.13, and 3.14. It also checks formatting,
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
- [RFC 10024, Hybrid key agreement for TLS 1.3](https://datatracker.ietf.org/doc/html/rfc10024)
