"""Validate a bounded inventory and prioritize migration under an explicit scenario."""

import csv
import io
from collections import Counter
from dataclasses import asdict, dataclass

FIELDS = (
    "asset",
    "owner",
    "algorithm",
    "use",
    "exposure",
    "criticality",
    "protection_years",
    "migration_years",
    "status",
)
MAX_BYTES = 128 * 1024
MAX_ROWS = 500
ALGORITHMS = {
    "RSA": {"Key establishment", "Signature"},
    "ECDH": {"Key establishment"},
    "X25519": {"Key establishment"},
    "ECDSA": {"Signature"},
    "Ed25519": {"Signature"},
    "AES-128": {"Data encryption"},
    "AES-256": {"Data encryption"},
    "SHA-256": {"Digest"},
    "ML-KEM-768": {"Key establishment"},
    "X25519 + ML-KEM-768": {"Key establishment"},
    "ML-DSA-65": {"Signature"},
    "SLH-DSA": {"Signature"},
    "Unknown": {"Key establishment", "Signature", "Data encryption", "Digest"},
}
VULNERABLE = {"RSA", "ECDH", "X25519", "ECDSA", "Ed25519"}
STANDARDIZED_PQ = {"ML-KEM-768", "ML-DSA-65", "SLH-DSA"}
HYBRID = "X25519 + ML-KEM-768"
PRIORITIES = ("Urgent", "High", "Plan", "Discover", "Validate", "Monitor")
HARVEST_LEVELS = (
    "Retention overlaps horizon",
    "Migration window closing",
    "Within planning window",
    "Unknown protection",
    "Verify fallback",
    "Outside scope",
)
EXPOSURE = {"Internal": 0, "Partner": 1, "Public": 2}
CRITICALITY = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}
STATUS = {"Unplanned": 2, "Planned": 1, "Piloting": 0, "Deployed": 0}


@dataclass(frozen=True)
class Asset:
    asset: str
    owner: str
    algorithm: str
    use: str
    exposure: str
    criticality: str
    protection_years: int
    migration_years: int
    status: str


@dataclass(frozen=True)
class Finding:
    asset: str
    owner: str
    algorithm: str
    use: str
    exposure: str
    criticality: str
    status: str
    protection_years: int
    migration_years: int
    scenario_years: int
    planning_margin_years: int | None
    harvest_risk: str
    score: int
    priority: str
    next_action: str


def parse_inventory(raw: bytes) -> list[Asset]:
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("Provide a UTF-8 CSV between 1 byte and 128 KiB.")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("The inventory must be UTF-8.") from error
    if "\0" in content:
        raise ValueError("The inventory contains a null character.")
    reader = csv.DictReader(io.StringIO(content, newline=""), strict=True)
    assets = []
    seen = set()
    try:
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Use the sample CSV headers in the same order.")
        for row in reader:
            if len(assets) == MAX_ROWS:
                raise ValueError(f"Use at most {MAX_ROWS} rows.")
            try:
                asset = _parse_row(row)
                identity = (asset.asset.casefold(), asset.use, asset.algorithm)
                if identity in seen:
                    raise ValueError("Duplicate asset, use, and algorithm.")
                seen.add(identity)
                assets.append(asset)
            except ValueError as error:
                raise ValueError(f"CSV line {reader.line_num}. {error}") from error
    except csv.Error as error:
        raise ValueError(f"Invalid CSV near line {reader.line_num}. {error}") from error
    if not assets:
        raise ValueError("Include at least one inventory record.")
    return assets


def _parse_row(row: dict[str, str]) -> Asset:
    if None in row or any(value is None for value in row.values()):
        raise ValueError("The row must contain every column exactly once.")
    data = {key: value.strip() for key, value in row.items()}
    for field in ("asset", "owner"):
        if not 1 <= len(data[field]) <= 100 or not data[field].isprintable():
            raise ValueError(f"{field} must contain 1–100 printable characters.")
    if data["use"] not in ALGORITHMS.get(data["algorithm"], ()):
        raise ValueError("Unsupported algorithm and use combination.")
    for field, choices in (
        ("exposure", EXPOSURE),
        ("criticality", CRITICALITY),
        ("status", STATUS),
    ):
        if data[field] not in choices:
            raise ValueError(f"Invalid {field}. Choose from {', '.join(choices)}.")
    years = []
    for field in ("protection_years", "migration_years"):
        value = data[field]
        if len(value) > 2 or not value.isascii() or not value.isdecimal() or int(value) > 50:
            raise ValueError(f"{field} must be a whole number from 0 to 50.")
        years.append(int(value))
    return Asset(
        data["asset"],
        data["owner"],
        data["algorithm"],
        data["use"],
        data["exposure"],
        data["criticality"],
        *years,
        data["status"],
    )


def assess(assets: list[Asset], scenario_years: int) -> list[Finding]:
    if not 1 <= scenario_years <= 50:
        raise ValueError("The scenario horizon must be 1–50 years.")
    findings = [_assess_asset(asset, scenario_years) for asset in assets]
    return sorted(findings, key=lambda item: (-item.score, item.asset.casefold(), item.use))


def _assess_asset(asset: Asset, scenario_years: int) -> Finding:
    margin = None
    score = 0
    if asset.algorithm in VULNERABLE:
        window = asset.migration_years
        if asset.use == "Key establishment":
            window += asset.protection_years
            action = "Confirm protocol and vendor support for PQ or approved hybrid key exchange."
        else:
            action = (
                "Pilot PQ signing and verify trust chain, verifier, and rollback compatibility."
            )
        margin = scenario_years - window
        urgency = 4 if margin <= 0 else 2 if margin <= 3 else 0
        score = 4 + EXPOSURE[asset.exposure] + CRITICALITY[asset.criticality]
        score += STATUS[asset.status] + urgency
        if asset.status == "Deployed":
            action = (
                "Verify whether the listed legacy path or fallback is still negotiable. " + action
            )
        priority = "Urgent" if score >= 11 else "High" if score >= 8 else "Plan"
    elif asset.algorithm == "Unknown":
        score = 8 + EXPOSURE[asset.exposure] + CRITICALITY[asset.criticality]
        priority = "Discover"
        action = "Identify the deployed primitive, parameters, protocol, and crypto provider."
    elif asset.algorithm in STANDARDIZED_PQ or asset.algorithm == HYBRID:
        priority = "Validate"
        action = "Verify interoperability, operational controls, and any classical fallback."
    else:
        priority = "Monitor"
        action = "Review required security strength, retention, and protocol configuration."
    return Finding(
        **asdict(asset),
        scenario_years=scenario_years,
        planning_margin_years=margin,
        harvest_risk=_harvest_risk(asset, scenario_years),
        score=score,
        priority=priority,
        next_action=action,
    )


def _harvest_risk(asset: Asset, horizon: int) -> str:
    if asset.use != "Key establishment":
        return "Outside scope"
    if asset.algorithm == "Unknown":
        return "Unknown protection"
    if asset.algorithm not in VULNERABLE:
        return "Verify fallback"
    if asset.protection_years == 0:
        return "Outside scope"
    if asset.protection_years >= horizon:
        return "Retention overlaps horizon"
    if asset.protection_years + asset.migration_years >= horizon:
        return "Migration window closing"
    return "Within planning window"


def asset_count(findings: list[Finding]) -> int:
    return len({row.asset.casefold() for row in findings})


def export_summary(findings: list[Finding], scenario_years: int) -> str:
    priorities = Counter(row.priority for row in findings)
    harvest = Counter(row.harvest_risk for row in findings)
    return "\n".join(
        [
            "# QuantumShield migration assessment",
            "",
            f"Scenario horizon: {scenario_years} years",
            f"Distinct assets: {asset_count(findings)}",
            f"Cryptographic uses: {len(findings)}",
            "",
            "## Migration priority",
            "",
            *[f"- {level}: {priorities[level]}" for level in PRIORITIES],
            "",
            "## Harvest-now-decrypt-later indicators",
            "",
            *[f"- {level}: {harvest[level]}" for level in HARVEST_LEVELS],
            "",
            "The horizon is hypothetical. Verify vendor support and any legacy fallback.",
            "Use the detailed CSV for owners, planning margins, and specific next actions.",
            "",
        ]
    )


def export_findings(findings: list[Finding]) -> bytes:
    """Escape user-controlled text that spreadsheet editors might interpret as formulas."""
    destination = io.StringIO(newline="")
    writer = csv.DictWriter(destination, fieldnames=tuple(Finding.__dataclass_fields__))
    writer.writeheader()
    for finding in findings:
        row = asdict(finding)
        for field in ("asset", "owner"):
            row[field] = spreadsheet_text(row[field])
        writer.writerow(row)
    return destination.getvalue().encode("utf-8-sig")


def spreadsheet_text(value: str) -> str:
    """Keep inventory text literal in the report and Streamlit's table download."""
    return "'" + value if value.startswith(tuple("=+-@＝＋－＠")) else value
