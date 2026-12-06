from pathlib import Path

from quantumshield.dashboard import executive_metrics, filter_findings, leadership_report
from quantumshield.readiness import assess, parse_inventory

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_inventory.csv"


def test_dashboard_measures_distinguish_assets_and_uses():
    findings = assess(parse_inventory(SAMPLE.read_bytes()), 10)
    baseline = executive_metrics(findings)
    assert baseline.assets == 120
    assert baseline.high_priority_uses == 66
    assert baseline.harvest_exposed_assets == 25
    assert 0 < baseline.pq_deployed_uses < baseline.public_key_uses < 121
    chosen = filter_findings(findings, "Payments Platform", "Public")
    assert executive_metrics(chosen).assets == 10
    assert executive_metrics(chosen).vulnerable_assets == 10
    assert not filter_findings(findings, "Payments Platform", "Internal")
    assert "Assets assessed: 10" in leadership_report(chosen, 10)
    assert "No public-key uses in this view" in leadership_report([], 10)
