from dataclasses import replace
from datetime import UTC, datetime
from io import BytesIO
from json import loads
from pathlib import Path

import pytest
from docx import Document
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

from quantumshield.crypto_lab import run_benchmark, run_hybrid_benchmark
from quantumshield.demo import PUBLIC_MODE_ENV, public_mode
from quantumshield.readiness import assess, parse_inventory
from quantumshield.report_exports import MAX_EXPORT_BYTES, ReportSizeError, render_report
from quantumshield.reporting import Experiment, ReportType, build_report

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 6, 12, tzinfo=UTC)


@pytest.fixture(scope="module")
def evidence():
    return {
        "benchmark": ("Classical primitives", 3, 32, run_benchmark("Classical primitives", 3, 32)),
        "hybrid": (3, run_hybrid_benchmark(3)),
        "experiments": (
            Experiment(
                "Bell experiment",
                (("Shots", 64),),
                {"00": 31, "11": 33},
                {"00": 0.5, "11": 0.5},
                "The two readouts agree.",
            ),
        ),
    }


def _findings(horizon):
    return assess(parse_inventory((ROOT / "data/sample_inventory.csv").read_bytes()), horizon)


@pytest.mark.parametrize("kind", list(ReportType))
def test_each_report_renders_and_opens(kind, evidence):
    report = build_report(
        kind,
        _findings(25),
        25,
        "Synthetic inventory",
        organization="Research & <Development>",
        generated_at=NOW,
        **evidence,
    )
    pdf = PdfReader(BytesIO(render_report(report, "PDF")))
    text = "\n".join(p.extract_text() for p in pdf.pages)
    word = Document(BytesIO(render_report(report, "Word")))
    assert "Research & <Development>" in text
    assert "25-year planning scenario" in text
    assert "Page 1" in pdf.pages[0].extract_text()
    assert "Research & <Development>" in [
        p.text.removeprefix("Prepared for ") for p in word.paragraphs
    ]
    assert word.inline_shapes
    assert any("Executive summary" == p.text for p in word.paragraphs)
    assert "PAGE" in word.sections[0].footer._element.xml
    assert all("w:tblHeader" in table.rows[0]._tr.xml for table in word.tables)
    assert loads(render_report(report, "JSON"))["kind"] == kind.value
    assert render_report(report, "CSV").startswith(b"\xef\xbb\xbf")
    if kind == ReportType.COMPREHENSIVE:
        assert pdf.pages[1].extract_text().find("Contents") >= 0
        assert "w:hyperlink" in word._element.xml
        assert len(pdf.pages) >= 3
        assert "Bell experiment" in text


def test_scope_and_safe_machine_exports():
    low = build_report(ReportType.RISK, _findings(10), 10, "Synthetic inventory")
    high = build_report(ReportType.RISK, _findings(25), 25, "Synthetic inventory")
    assert "25 assets" in " ".join(low.sections[0].paragraphs)
    assert "0 assets" in " ".join(high.sections[0].paragraphs)
    injected = replace(_findings(10)[0], asset="=1+1")
    report = build_report(
        ReportType.INVENTORY,
        [injected],
        10,
        "Uploaded inventory",
        title="\x01  +Sample  ",
    )
    csv = render_report(report, "CSV").decode("utf-8-sig")
    assert "'+Sample" in csv and "'=1+1" in csv
    assert loads(render_report(report, "JSON"))["title"] == "+Sample"
    filtered = replace(low, sections=(low.sections[1],))
    assert b"Executive summary" not in render_report(filtered, "JSON")


def test_missing_invalid_and_oversized_inputs(monkeypatch):
    with pytest.raises(ValueError, match="Run the corresponding"):
        build_report(ReportType.HYBRID, [], 10, "Synthetic inventory")
    with pytest.raises(ValueError, match="100 characters"):
        build_report(ReportType.RISK, [], 10, "Synthetic inventory", title="a" * 101)
    with pytest.raises(ValueError, match="selected scenario"):
        build_report(ReportType.RISK, _findings(25), 10, "Synthetic inventory")
    empty = build_report(ReportType.RISK, [], 10, "Synthetic inventory")
    assert "0 distinct assets" in empty.sections[0].paragraphs[0]
    with pytest.raises(ValueError, match="format"):
        render_report(empty, "HTML")
    monkeypatch.setattr("quantumshield.report_exports.MAX_EXPORT_BYTES", MAX_EXPORT_BYTES // 2048)
    with pytest.raises(ReportSizeError):
        render_report(empty, "PDF")


def test_cloud_checkout_uses_public_mode(monkeypatch):
    monkeypatch.delenv(PUBLIC_MODE_ENV, raising=False)
    monkeypatch.setattr("quantumshield.demo._COMMUNITY_CLOUD_CHECKOUT", ROOT)
    assert public_mode()


def _click(app, label):
    next(button for button in app.button if button.label == label).click().run(timeout=30)


def test_report_download_state_is_session_local():
    first = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    second = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    _click(first, "Download Comprehensive Security Report")
    _click(second, "Download Comprehensive Security Report")
    first.text_input[0].set_value("Fictional First").run()
    _click(first, "Generate report")
    assert not first.exception
    assert (
        "Fictional First"
        in PdfReader(BytesIO(first.session_state["generated_report"][2])).pages[0].extract_text()
    )
    assert "generated_report" not in second.session_state
    first.text_input[0].set_value("New selection").run()
    assert "generated_report" not in first.session_state
    _click(second, "Generate report")
    assert (
        "Fictional First"
        not in PdfReader(BytesIO(second.session_state["generated_report"][2]))
        .pages[0]
        .extract_text()
    )
