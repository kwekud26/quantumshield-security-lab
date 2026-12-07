# QuantumShield reporting

Open **Reports** from the sidebar or use **Download Comprehensive Security Report**
from **Executive Overview**. Choose a type and format, enter an optional title or
organization, and select the sections to include. Expand **Preview report contents**
to check the scope before selecting **Generate report**. When the file is ready,
select the download button. Changing the report configuration requires generation
again.

| Report | Results included |
| --- | --- |
| Executive Security Assessment | Leadership summary, current scenario, risk distribution, and next actions |
| Enterprise Quantum Risk Assessment | Asset and use counts, severity labels, retention overlap, and findings |
| Cryptographic Benchmark Analysis | Latest run's median and p95 timings, public artifact sizes, and check outcomes |
| Post-Quantum Migration Roadmap | Immediate, short-, medium-, and long-term actions based on priority and declared lead time |
| Enterprise Asset Inventory | Inventory records, algorithms, exposure, protection periods, and migration status |
| Quantum Computing Experiment Results | Latest measurement data and settings for each lab run in this session |
| Hybrid Key Establishment Analysis | Last hybrid run's timings, public artifact sizes, and tamper-check results |
| Comprehensive QuantumShield Security Assessment | Current inventory and scenario plus available lab evidence, with a cover and linked contents |

PDF and Word use the same report data. Long tables are capped in the presentation
formats and say how many rows are shown. Use JSON for structured report data or
CSV for a flat export that includes each selected table cell as a row with its
section, table, row number, field, and value. The existing detailed assessment,
roadmap and benchmark CSV downloads retain their established column layouts.

The risk and inventory reports use the full current inventory and the selected
planning horizon. Existing filtered CSV downloads continue to follow their
dashboard filters. Technical reports use only data from the current browser
session. Run an experiment or benchmark first to include its results. A commercial
migration plan still requires confirmation of protocols, vendors and retention
policies. These reports offer educational evidence and scenario-based planning
guidance. They are not certified audits.

## Privacy and limits

The app prepares files in memory and keeps only the latest report per session.
Reports have a 2 MiB ceiling. The public profile uses one shared compute
slot and limits document requests to one every five seconds per session.
There are no external conversion or AI services. In the public demo, use
fictional title and organization text. Treat live download URLs as private.
PDF uses a bundled typeface with limited Unicode coverage. Use Word or the UTF-8
exports for names outside the PDF font's coverage.

## Examples

Each sample uses the bundled synthetic inventory, an 11-year planning horizon, and
actual lab results from its browser session.

- [Comprehensive sample in PDF](reports/sample-comprehensive-report.pdf)
- [Comprehensive sample in Word](reports/sample-comprehensive-report.docx)
- [Report builder screenshot](reports/report-builder.png)
- [Report preview screenshot](reports/report-preview.png)
