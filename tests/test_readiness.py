import csv
import io
from pathlib import Path

import pytest

from quantumshield.readiness import (
    FIELDS,
    assess,
    asset_count,
    export_findings,
    export_summary,
    parse_inventory,
)

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_inventory.csv"
HEADER = ",".join(FIELDS)


def test_sample_changes_priority_with_horizon():
    assets = parse_inventory(SAMPLE.read_bytes())
    baseline = assess(assets, 10)
    distant = assess(assets, 25)
    assert len(baseline) == 121
    assert asset_count(baseline) == 120
    api = next(
        item
        for item in baseline
        if item.asset == "Customer API" and item.use == "Key establishment"
    )
    assert api.planning_margin_years == -5
    assert api.harvest_risk == "Retention overlaps horizon"
    assert sum(item.priority == "Urgent" for item in baseline) == 34
    assert sum(item.priority == "Urgent" for item in distant) == 9
    assert not any(item.harvest_risk == "Retention overlaps horizon" for item in distant)
    assert {item.priority for item in baseline} >= {"Discover", "Validate", "Monitor"}


@pytest.mark.parametrize(
    "row,expected",
    [
        ("a,b,RSA,Signature,Public,Critical,0,2,Planned,extra", "every column"),
        ("a,b,RSA,Signature,Public,Critical,-1,2,Planned", "protection_years"),
        ("a,b,AES-256,Signature,Public,Critical,0,2,Planned", "combination"),
        ("a,b,RSA,Signature,External,Critical,0,2,Planned", "exposure"),
        (" ,b,RSA,Signature,Public,Critical,0,2,Planned", "printable"),
        ('"a,b,RSA,Signature,Public,Critical,0,2,Planned', "Invalid CSV"),
    ],
)
def test_invalid_rows(row, expected):
    with pytest.raises(ValueError, match=expected):
        parse_inventory(f"{HEADER}\n{row}\n".encode())


def test_formula_prefixes_escaped_and_margin_remains_numeric():
    inventory = f"{HEADER}\n=1+1,＠Ops,RSA,Key establishment,Public,High,9,4,Planned"
    report = export_findings(assess(parse_inventory(inventory.encode()), 10))
    row = next(csv.DictReader(io.StringIO(report.decode("utf-8-sig"))))
    assert row["asset"] == "'=1+1"
    assert row["owner"] == "'＠Ops"
    assert row["planning_margin_years"] == "-3"


@pytest.mark.parametrize(
    "algorithm,use,years,lead,expected",
    [
        ("RSA", "Key establishment", 10, 1, "Retention overlaps horizon"),
        ("X25519", "Key establishment", 6, 4, "Migration window closing"),
        ("ECDH", "Key establishment", 6, 3, "Within planning window"),
        ("X25519", "Key establishment", 0, 15, "Outside scope"),
        ("RSA", "Signature", 15, 4, "Outside scope"),
        ("Unknown", "Key establishment", 10, 1, "Unknown protection"),
        ("X25519 + ML-KEM-768", "Key establishment", 10, 1, "Verify fallback"),
    ],
)
def test_harvest_classification(algorithm, use, years, lead, expected):
    row = f"a,b,{algorithm},{use},Partner,High,{years},{lead},Deployed"
    findings = assess(parse_inventory(f"{HEADER}\n{row}\n".encode()), 10)
    assert findings[0].harvest_risk == expected
    assert f"- {expected}: 1" in export_summary(findings, 10)


def test_duplicate_record_and_empty_input_validation():
    row = "a,b,X25519,Key establishment,Public,High,5,2,Planned"
    with pytest.raises(ValueError, match="Duplicate"):
        parse_inventory(f"{HEADER}\n{row}\n{row}\n".encode())
    with pytest.raises(ValueError, match="at least one"):
        parse_inventory(HEADER.encode())
    with pytest.raises(ValueError, match="UTF-8"):
        parse_inventory(b"\xff")
    with pytest.raises(ValueError, match="scenario horizon"):
        assess([], 51)
