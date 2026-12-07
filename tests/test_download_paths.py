"""The downloadable routes all use the same report engine and declared file formats."""

import csv
import io
import json
from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

from quantumshield import report_ui, workspace
from quantumshield.report_exports import FORMATS, render_raw_table
from quantumshield.reporting import ReportType, Table

APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def downloads(monkeypatch):
    recorded = {}
    real_download = report_ui.download_file

    def capture(label, data, filename, format_name, **kwargs):
        recorded[label] = (data, filename, format_name)
        return real_download(label, data, filename, format_name, **kwargs)

    monkeypatch.setattr(report_ui, "download_file", capture)
    monkeypatch.setattr(workspace, "download_file", capture)
    return recorded


def _app():
    return AppTest.from_file(str(APP), default_timeout=30).run()


def _nav(app, page):
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception


def _widget(widgets, label):
    return next(widget for widget in widgets if widget.label == label)


def _click(app, label):
    _widget(app.button, label).click().run()
    assert not app.exception


def _prepare(app, page):
    _nav(app, page)
    if page == "Cryptography Benchmarks":
        _click(app, "Run benchmark")
    if page == "Hybrid Key Establishment":
        _click(app, "Run hybrid exchange")


def _visible_downloads(app):
    return {element.proto.label: element.proto.url for element in app.get("download_button")}


REPORT_ROUTES = (
    ("Executive Overview", "Build executive summary", ReportType.EXECUTIVE, "Executive Summary"),
    (
        "Executive Overview",
        "Download Comprehensive Security Report",
        ReportType.COMPREHENSIVE,
        ReportType.COMPREHENSIVE.value,
    ),
    (
        "Quantum Computing Lab",
        "Build quantum experiment report",
        ReportType.EXPERIMENT,
        ReportType.EXPERIMENT.value,
    ),
    (
        "Quantum Algorithms",
        "Build quantum experiment report",
        ReportType.EXPERIMENT,
        ReportType.EXPERIMENT.value,
    ),
    ("Cryptography Benchmarks", "Build benchmark report", ReportType.BENCHMARK, "Benchmark Report"),
    (
        "Hybrid Key Establishment",
        "Build hybrid exchange report",
        ReportType.HYBRID,
        ReportType.HYBRID.value,
    ),
    (
        "Enterprise Risk Assessment",
        "Build detailed assessment",
        ReportType.RISK,
        "Detailed Assessment",
    ),
    (
        "Enterprise Risk Assessment",
        "Build complete asset inventory report",
        ReportType.INVENTORY,
        ReportType.INVENTORY.value,
    ),
    (
        "Migration Roadmap",
        "Build migration roadmap report",
        ReportType.ROADMAP,
        "Migration Roadmap",
    ),
)


@pytest.mark.parametrize(("page", "shortcut", "kind", "name"), REPORT_ROUTES)
def test_contextual_report_paths_default_to_a_real_pdf(downloads, page, shortcut, kind, name):
    app = _app()
    _prepare(app, page)
    _click(app, shortcut)
    assert app.sidebar.radio[0].value == "Reports"
    assert _widget(app.selectbox, "Report type").value == kind
    assert _widget(app.selectbox, "File format").value == "PDF"
    assert _visible_downloads(app) == {}
    _click(app, "Generate report")
    label = f"Download {name} (PDF)"
    visible = _visible_downloads(app)
    assert set(visible) == {label}
    data, _, fmt = downloads[label]
    assert fmt == "PDF"
    assert kind.value in " ".join(PdfReader(io.BytesIO(data)).pages[0].extract_text().split())


@pytest.mark.parametrize("format_name", list(FORMATS))
def test_reports_has_one_export_and_correct_format_for_the_selected_type(downloads, format_name):
    app = _app()
    _nav(app, "Reports")
    assert not any(h.value in {"Assessment reports", "Benchmark results"} for h in app.subheader)
    assert _widget(app.selectbox, "Report type").value == ReportType.EXECUTIVE
    _widget(app.selectbox, "File format").set_value(format_name).run()
    _click(app, "Generate report")
    assert len(_visible_downloads(app)) == 1
    label = next(iter(_visible_downloads(app)))
    assert label.endswith(f"({format_name})")
    data, _, fmt = downloads[label]
    assert fmt == format_name
    if fmt == "Word":
        assert Document(io.BytesIO(data)).core_properties.title == ReportType.EXECUTIVE.value
    elif fmt == "CSV":
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
        assert any(row["field"] == "Horizon (years)" and row["value"] == "10" for row in rows)
    elif fmt == "JSON":
        result = json.loads(data)
        assert result["horizon"] == 10 and result["kind"] == ReportType.EXECUTIVE.value
    else:
        assert PdfReader(io.BytesIO(data)).pages


@pytest.mark.parametrize(
    ("page", "dataset", "column", "count"),
    (
        ("Executive Overview", "executive", "scenario_years", 121),
        ("Enterprise Risk Assessment", "assessment", "scenario_years", 121),
        ("Migration Roadmap", "roadmap", "scenario_years", 121),
        ("Cryptography Benchmarks", "benchmark timing", "median_us", 4),
        ("Hybrid Key Establishment", "hybrid timing", "median_us", 3),
    ),
)
def test_dashboard_raw_exports_and_no_text_downloads(downloads, page, dataset, column, count):
    app = _app()
    _prepare(app, page)
    sample_label = "Download sample inventory (CSV)"
    extra = {sample_label} if page == "Enterprise Risk Assessment" else set()
    csv_label = f"Export {dataset} raw data (CSV)"
    assert set(_visible_downloads(app)) == {csv_label} | extra
    data, _, fmt = downloads[csv_label]
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
    assert fmt == "CSV" and len(rows) == count and column in rows[0]
    if extra:
        assert downloads[sample_label][0] == (APP.parent / "data/sample_inventory.csv").read_bytes()
    _widget(app.selectbox, f"{dataset} raw data format").set_value("JSON").run()
    json_label = f"Export {dataset} raw data (JSON)"
    assert set(_visible_downloads(app)) == {json_label} | extra
    data, _, fmt = downloads[json_label]
    rows = json.loads(data)["rows"]
    assert fmt == "JSON" and len(rows) == count and column in rows[0]


def test_filtered_report_and_raw_export_follow_current_context(downloads):
    app = _app()
    _nav(app, "Enterprise Risk Assessment")
    app.slider[0].set_value(25).run()
    priority = next(w for w in app.selectbox if "priority" in w.label.lower())
    priority.set_value("Urgent").run()
    _widget(app.selectbox, "assessment raw data format").set_value("JSON").run()
    raw = json.loads(downloads["Export assessment raw data (JSON)"][0])
    assert raw["scenario_years"] == 25
    assert len(raw["rows"]) == 9
    assert {row["priority"] for row in raw["rows"]} == {"Urgent"}
    _click(app, "Build detailed assessment")
    _widget(app.selectbox, "File format").set_value("JSON").run()
    _click(app, "Generate report")
    report = json.loads(downloads["Export Detailed Assessment data (JSON)"][0])
    assert report["scope"] == "Migration priority: Urgent"
    assert report["horizon"] == 25
    findings = next(
        table
        for part in report["sections"]
        for table in part["tables"]
        if table["caption"] == "Assessment findings in current priority order"
    )
    assert len(findings["rows"]) == 9
    _widget(app.checkbox, "Use dashboard filters").uncheck().run()
    assert _visible_downloads(app) == {}


def test_unrelated_pages_offer_no_untracked_downloads():
    app = _app()
    for page in ("Quantum Computing Lab", "Quantum Algorithms", "Help & Documentation"):
        _nav(app, page)
        assert _visible_downloads(app) == {}


def test_new_report_type_resets_the_format_to_pdf():
    app = _app()
    _nav(app, "Reports")
    _widget(app.selectbox, "File format").set_value("JSON").run()
    _widget(app.selectbox, "Report type").set_value(ReportType.RISK).run()
    assert _widget(app.selectbox, "File format").value == "PDF"


def test_raw_csv_escapes_formulas_and_json_preserves_text():
    table = Table(("Asset", "Owner"), (("=1+1", "＠example"),))
    csv_bytes = render_raw_table(table, "CSV", {})
    assert csv_bytes.decode("utf-8-sig").splitlines()[1] == "'=1+1,'＠example"
    assert json.loads(render_raw_table(table, "JSON", {})) == {
        "rows": [{"Asset": "=1+1", "Owner": "＠example"}],
    }
