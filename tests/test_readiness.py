import csv
import io
from pathlib import Path

import pytest

from quantumshield.readiness import FIELDS, assess, export_findings, parse_inventory

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_inventory.csv"
HEADER = ",".join(FIELDS)


def test_sample_changes_priority_with_horizon():
    assets = parse_inventory(SAMPLE.read_bytes())
    baseline = assess(assets, 10)
    distant = assess(assets, 25)
    assert len(baseline) == 7
    assert baseline[0].asset == "Customer API"
    assert baseline[0].planning_margin_years == -5
    assert sum(item.priority == "Urgent" for item in baseline) == 2
    assert sum(item.priority == "Urgent" for item in distant) == 1
    assert {item.priority for item in baseline} >= {"Discover", "Validate", "Monitor"}


@pytest.mark.parametrize(
    "row,expected",
    [
        ("a,b,RSA,Signature,Public,Critical,0,2,Planned,extra", "every column"),
        ("a,b,RSA,Signature,Public,Critical,-1,2,Planned", "protection_years"),
        ("a,b,AES-256,Signature,Public,Critical,0,2,Planned", "combination"),
        ('"a,b,RSA,Signature,Public,Critical,0,2,Planned', "Invalid CSV"),
    ],
)
def test_invalid_rows(row, expected):
    with pytest.raises(ValueError, match=expected):
        parse_inventory(f"{HEADER}\n{row}\n".encode())


def test_formula_prefixes_escaped_and_margin_remains_numeric():
    inventory = f"{HEADER}\n=1+1,@Ops,RSA,Key establishment,Public,High,9,4,Planned"
    report = export_findings(assess(parse_inventory(inventory.encode()), 10))
    row = next(csv.DictReader(io.StringIO(report.decode("utf-8-sig"))))
    assert row["asset"] == "'=1+1"
    assert row["owner"] == "'@Ops"
    assert row["planning_margin_years"] == "-3"
