# Public demonstration profile

[Launch the public QuantumShield demo](https://quantumshield-security-lab.streamlit.app/)
on Streamlit Community Cloud. Open it in a browser and choose **Start guided demo**
from **Executive Overview**. No installation or account is required.

QuantumShield's public entry point is `public_demo.py`. It opens the same nine
workspace sections with a fictional inventory of 120 assets and 121 cryptographic
uses. All circuit inputs and benchmark payloads are synthetic. The app does not
require provider secrets, GitHub tokens at runtime, cloud accounts, a database,
or storage volumes.

## Hosting evaluation

Pricing and limits were checked on December 6, 2026.

| Platform | Cost and constraints | Fit |
| --- | --- | --- |
| Streamlit Community Cloud | $0. Apps without traffic for 12 hours sleep. Resource limits and cold starts apply. [Cloud overview](https://docs.streamlit.io/deploy/streamlit-community-cloud) · [Sleep and resource limits](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app) | First choice for the public Python app. It deploys directly from the GitHub repository. |
| Render Free | Free compute with 0.1 CPU, 512 MB memory, and 750 free instance hours per workspace each month. Web services spin down after 15 idle minutes and wake in about a minute. Bandwidth and build quotas also apply. [Compute plans](https://render.com/docs/compute-plans) · [Free tier limits](https://render.com/docs/free) | Docker fallback with limited parallel throughput. `render.yaml` explicitly selects Free. |
| Hugging Face Docker Spaces | CPU Basic has no hourly charge, but creating a Docker Space on it requires a paid subscription under the current terms. [Spaces hardware and eligibility](https://huggingface.co/docs/hub/en/spaces-overview) | Excluded from the free deployment path. |
| Google Cloud Run | Has a free usage allowance on a billing account. Open WebSockets count toward billed activity and are subject to request timeouts. [Pricing](https://cloud.google.com/run/pricing) · [WebSocket behavior](https://docs.cloud.google.com/run/docs/triggering/websockets) | A possible managed container host after approval of billing and spending controls. |

## Resource and data boundaries

| Control | Public profile | Local profile |
| --- | --- | --- |
| Quantum simulation | 1,024 shots per run, up to four Grover search qubits and five iterations, fixed toy Shor examples, and at most 13 simulated qubits | 4,096 shots per run, up to five Grover search qubits and eight iterations, same fixed Shor examples |
| Compute | One active simulation, benchmark, or report render per process, one Aer simulation thread, and up to eight cached Shor results | Existing local execution behavior |
| Benchmarks | Up to eight samples per operation and 16 KiB per synthetic payload. New benchmark attempts are spaced five seconds apart within a browser session. | Up to 30 samples per operation and 64 KiB per synthetic payload |
| Inventory | The workspace uses the bundled inventory for assessments, roadmaps, and reports. Upload and reset controls are disabled in the public UI. | One UTF-8 CSV per upload, up to 128 KiB and 500 rows after parsing |
| Reporting | One generated file per session, up to 2 MiB per file, with a five-second interval between requests. ReportLab and python-docx run in the app process. | Same file-size and per-session storage limits |
| Transport and errors | The Streamlit project config caps the upload transport at 1 MB and WebSocket messages at 4 MB. Detailed Python exceptions are hidden from visitors. | Same transport limits and browser error setting. Detailed errors are available in the terminal logs. |

The public profile never reads uploaded inventory from session state. The framework
keeps its generic transport under the shared limit. Public assessment reports
derive only from the bundled inventory. Benchmarks return operation timing, public
artifact sizes, and check outcomes. Generated private keys and shared secrets stay
in process memory. The anonymous profile has no cross-session visitor quota or
availability guarantee. The process rejects overlapping compute instead of adding
a queue. Provider request limits and idle sleep still apply.

## Reproduce the Streamlit Community Cloud deployment

1. In [Community Cloud](https://share.streamlit.io/), sign in and connect the
   public GitHub repository `kwekud26/quantumshield-security-lab`.
2. Create an app from `main` with the entry point `public_demo.py`. Select Python
   3.13 in Advanced settings when available. Leave the Secrets field empty.
3. Open the assigned URL in a fresh browser session. Confirm the sidebar says
   **Public demo · Synthetic data only** and the inventory upload control is absent.
4. Verify all nine navigation sections with the checklist below. Check the URL from
   a signed-out browser before sharing it. The provider might need time to start
   the app after inactivity. [Community Cloud deploy guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

The app also enables public mode for Community Cloud checkouts under `/mount/src`.
An existing Community Cloud app deployed with `app.py` can explicitly enable public mode
by setting `QUANTUMSHIELD_PUBLIC_DEMO = "1"` at the top level of **Settings → Secrets**.
This flag is public configuration. Verify the public-mode sidebar label and the
absence of an uploader in a fresh signed-out session after saving.
[Community Cloud app settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app/app-settings)

For Render, use the checked-in Blueprint with the **Free** plan, public mode enabled,
and no credentials, databases, or volumes. Confirm the plan and any usage charges
before applying the Blueprint. Free instances can suspend or restart.

## Run the same public profile locally

```powershell
.\.venv\Scripts\python -m streamlit run public_demo.py
```

The default binding is local. From the nine sections, check:

1. **Executive Overview** shows 120 distinct assets and downloads a filtered report.
2. **Quantum Computing Lab** runs the Bell pair with the public shot limit.
3. **Quantum Algorithms** recovers toy Shor factors and runs Grover with the capped controls.
4. **Cryptography Benchmarks** runs a synthetic payload and offers a timing CSV.
5. **Hybrid Key Establishment** derives matching keys and rejects modified inputs.
6. **Enterprise Risk Assessment** adjusts the scenario and offers sample downloads without an uploader.
7. **Migration Roadmap** filters by an owner from the bundled inventory.
8. **Reports** starts with PDF and offers Word, CSV, or JSON using the current scenario
   and lab results. Dashboard raw exports clearly identify CSV or JSON.
   [Reporting guide and samples](reporting.md)
9. **Help & Documentation** explains the concepts and starts the guided demo.

## Hosted browser verification

On December 6, 2026, a fresh signed-out Chrome session exercised all nine hosted
sections and completed all five steps of **Start guided demo**. The walkthrough
ran a Bell circuit, factored 15 and 21 in the Shor lab, ran Grover search, downloaded
benchmark timings, completed the hybrid exchange, changed the risk horizon,
filtered the migration queue, and checked the exported reports.

The deployed public profile uses the bundled synthetic inventory and hides the
inventory uploader. **Help & Documentation** displays the running version.
See the [reporting guide](reporting.md) for the available document and raw-data
formats.

![Enterprise Risk Assessment in the v1.2.0 public profile with the bundled inventory and uploads disabled](screenshots/v1.2.0-risk.png)

## Local verification

Chrome exercised all nine sections of the public profile with the bundled data.
A local Docker container configured for 512 MiB of memory and 0.1 CPU passed
its health check, ran the Bell circuit, and passed the hybrid key establishment
checks. These earlier local captures document the initial public profile.

![QuantumShield public demo overview showing asset, exposure, and migration metrics](local-demo-overview.png)

![QuantumShield public demo enterprise risk assessment using the bundled inventory](local-demo-assessment.png)
