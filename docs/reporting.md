# QuantumShield reporting

Open **Reports** from the sidebar or use **Download Comprehensive Security Report**
from **Executive Overview**. For the executive summary, select **Executive
Security Assessment**, accept the default **PDF**, and select **Generate
report**. The button then says **Download Executive Summary (PDF)**. To get an
editable copy, choose **Word** and generate it again. The same workspace handles
detailed assessments, benchmark reports, and migration roadmaps.

Enter an optional title or organization, choose sections, and expand **Preview
report contents** to check the scope. Changing the report configuration requires
generation again.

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
formats and say how many rows are shown. Report-builder JSON preserves the
selected report's sections. Report-builder CSV lists each selected table cell with
its section, table, row number, field, and value. For flat assessment, roadmap,
and timing tables, use the dashboard's **Export … raw data** button. These CSV
exports retain their established columns. The JSON option includes the available
scenario or benchmark settings. **Download sample inventory (CSV)** supplies
the template for the local import workflow.

Reports use the current planning horizon. The executive, detailed assessment, and
roadmap shortcuts carry their dashboard filters into the report builder. Clear
**Use dashboard filters** there to include the entire inventory. The complete
asset inventory report always uses the full inventory. Technical reports use only
data from the current browser session. Run the corresponding lab first. A commercial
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

## Release notes

The reporting update on `main` uses one PDF-first builder for professional
reports. It consolidates the former assessment and benchmark download blocks,
removes Markdown report downloads, and labels the file format on each action.
Raw exports use explicit CSV or JSON controls and preserve the current view.
