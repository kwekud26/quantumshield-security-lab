"""Report content assembled from the current assessment and prior session runs."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import StrEnum
from unicodedata import normalize

from quantumshield.crypto_lab import BenchmarkResult
from quantumshield.dashboard import executive_metrics, filter_findings
from quantumshield.readiness import MAX_ROWS, PRIORITIES, Finding


class ReportType(StrEnum):
    EXECUTIVE = "Executive Security Assessment"
    RISK = "Enterprise Quantum Risk Assessment"
    BENCHMARK = "Cryptographic Benchmark Analysis"
    ROADMAP = "Post-Quantum Migration Roadmap"
    INVENTORY = "Enterprise Asset Inventory"
    EXPERIMENT = "Quantum Computing Experiment Results"
    HYBRID = "Hybrid Key Establishment Analysis"
    COMPREHENSIVE = "Comprehensive QuantumShield Security Assessment"


@dataclass(frozen=True)
class AssessmentScope:
    owner: str | None = None
    exposure: str | None = None
    priority: str | None = None
    harvest: str | None = None

    def apply(self, findings: list[Finding]) -> list[Finding]:
        return [
            row
            for row in filter_findings(findings, self.owner, self.exposure)
            if (self.priority is None or row.priority == self.priority)
            and (self.harvest is None or row.harvest_risk == self.harvest)
        ]

    @property
    def description(self) -> str:
        return "; ".join(
            f"{label}: {value}"
            for label, value in (
                ("Owner", self.owner),
                ("Exposure", self.exposure),
                ("Migration priority", self.priority),
                ("Harvest risk", self.harvest),
            )
            if value is not None
        )


Cell = str | int | float | None
BenchmarkRun = tuple[str, int, int, BenchmarkResult]
HybridRun = tuple[int, BenchmarkResult]
MAX_METADATA_LENGTH = 100
EDUCATIONAL = "Scenario-based planning and educational evidence. This is not a certified audit."
RISK_REFERENCE = "NIST transition guidance: https://csrc.nist.gov/pubs/ir/8547/final"
PQC_REFERENCE = "NIST ML-KEM standard: https://csrc.nist.gov/pubs/fips/203/final"
SIGNATURE_REFERENCES = (
    "NIST ML-DSA standard: https://csrc.nist.gov/pubs/fips/204/final",
    "NIST SLH-DSA standard: https://csrc.nist.gov/pubs/fips/205/final",
)
QUANTUM_REFERENCE = "IBM Qiskit documentation: https://quantum.cloud.ibm.com/docs/en/api/qiskit"


@dataclass(frozen=True)
class Table:
    headers: tuple[str, ...]
    rows: tuple[tuple[Cell, ...], ...]
    caption: str = ""
    document_limit: int = 14


@dataclass(frozen=True)
class Chart:
    title: str
    unit: str
    bars: tuple[tuple[str, int | float], ...]


@dataclass(frozen=True)
class Section:
    title: str
    paragraphs: tuple[str, ...] = ()
    tables: tuple[Table, ...] = ()
    chart: Chart | None = None


@dataclass(frozen=True)
class Experiment:
    label: str
    settings: tuple[tuple[str, Cell], ...]
    counts: dict[str, int]
    probabilities: dict[str, float]
    interpretation: str


@dataclass(frozen=True)
class Report:
    kind: ReportType
    title: str
    organization: str
    generated_at: datetime
    source: str
    horizon: int
    sections: tuple[Section, ...]
    scope: str = ""


def clean_metadata(value: str) -> str:
    """Keep printable text and reject oversized or non-text inputs."""
    if not isinstance(value, str) or len(value) > MAX_METADATA_LENGTH:
        raise ValueError("Report titles and organization names must be at most 100 characters.")
    text = normalize("NFC", value)
    return " ".join("".join(c for c in text if c.isprintable() or c.isspace()).split())


def _finding_table(findings: Sequence[Finding]) -> Table:
    return Table(
        ("Asset", "Owner", "Algorithm / use", "Priority", "Harvest indicator", "Margin (years)"),
        tuple(
            (
                row.asset,
                row.owner,
                f"{row.algorithm} / {row.use}",
                row.priority,
                row.harvest_risk,
                row.planning_margin_years,
            )
            for row in findings
        ),
        "Assessment findings in current priority order",
    )


def _inventory_section(findings: Sequence[Finding]) -> Section:
    counts = Counter(row.algorithm for row in findings)
    return Section(
        "Asset inventory",
        ("One row represents a cryptographic use. An asset can appear more than once.",),
        (
            Table(
                (
                    "Asset",
                    "Owner",
                    "Algorithm",
                    "Use",
                    "Exposure",
                    "Criticality",
                    "Retention (yrs)",
                    "Lead time (yrs)",
                    "Status",
                ),
                tuple(
                    (
                        r.asset,
                        r.owner,
                        r.algorithm,
                        r.use,
                        r.exposure,
                        r.criticality,
                        r.protection_years,
                        r.migration_years,
                        r.status,
                    )
                    for r in findings
                ),
                "Inventory records",
            ),
        ),
        Chart("Most common cryptographic algorithms", "Uses", tuple(counts.most_common(8))),
    )


def _assessment_sections(findings: list[Finding], horizon: int) -> tuple[Section, ...]:
    metrics = executive_metrics(findings)
    counts = Counter(row.priority for row in findings)
    names = list(
        dict.fromkeys(
            row.asset for row in findings if row.priority in {"Urgent", "High", "Discover"}
        )
    )
    focus = (
        "Start with the owners of "
        + ", ".join(names[:3])
        + ". Confirm the algorithms, where data travels, and which legacy fallbacks still work."
        if names
        else "Review the inventory with system owners and confirm retention and fallback settings."
    )
    summary = Section(
        "Executive summary",
        (
            f"This report assessed {metrics.assets} distinct assets across {len(findings)} "
            f"cryptographic uses under a hypothetical {horizon}-year planning horizon.",
            f"{metrics.vulnerable_assets} assets list legacy public-key protection and "
            f"{metrics.high_priority_uses} uses rate Urgent or High. "
            f"{metrics.harvest_exposed_assets} assets have data that could still be sensitive "
            "if encrypted traffic captured today became readable within the scenario.",
            focus,
            "Record how long the underlying data must remain confidential and plan upgrades "
            "before retention and migration lead times overlap. Confirm each change in a pilot.",
        ),
    )
    kpis = Section(
        "Key performance indicators",
        tables=(
            Table(
                ("Measure", "Value"),
                (
                    ("Distinct assets assessed", metrics.assets),
                    ("Cryptographic uses", len(findings)),
                    ("Assets with legacy public-key protection", metrics.vulnerable_assets),
                    ("Urgent or High migration uses", metrics.high_priority_uses),
                    ("Assets with retention overlap", metrics.harvest_exposed_assets),
                    (
                        "Declared post-quantum deployments",
                        f"{metrics.pq_deployed_uses} of {metrics.public_key_uses} public-key uses"
                        if metrics.public_key_uses
                        else "No public-key uses in scope",
                    ),
                ),
            ),
        ),
    )
    risks = Section(
        "Security findings and business impact",
        (
            "Urgent and High flag time-sensitive legacy uses. Plan covers other legacy "
            "uses. Discover flags unknown protection. Validate and Monitor call for "
            "checking deployed controls and tracking changes.",
            "Capturing encrypted traffic today could expose long-lived data in the "
            "future. Signature migration is separate and protects trust in software, "
            "identities, and records.",
        ),
        (
            Table(("Priority", "Uses"), tuple((p, counts[p]) for p in PRIORITIES)),
            _finding_table(findings),
        ),
        Chart("Migration priority distribution", "Uses", tuple((p, counts[p]) for p in PRIORITIES)),
    )
    return summary, kpis, risks


PHASES = (
    ("Immediate", ("Urgent", "Discover"), "Assign an owner and confirm protection or fallback."),
    ("Short term", ("High",), "Pilot supported upgrades and document rollback criteria."),
    ("Medium term", ("Plan", "Validate"), "Stage migrations and check interoperability."),
    ("Long term", ("Monitor",), "Review crypto dependencies and retention regularly."),
)
JUSTIFICATION = {
    "Urgent": "Reduce exposure before the scenario window closes.",
    "High": "Protect important services before the migration window narrows.",
    "Plan": "Allow time for vendor and integration dependencies.",
    "Discover": "Resolve unknown protection so risk can be assessed.",
    "Validate": "Check that fallback and integration preserve protection.",
    "Monitor": "Maintain visibility as dependencies and retention change.",
}


def _roadmap(findings: Sequence[Finding]) -> Section:
    phase_rows = []
    actions = []
    for phase, priorities, advice in PHASES:
        rows = [r for r in findings if r.priority in priorities]
        phase_rows.append((phase, len(rows), advice))
        queue = tuple(
            (
                r.asset,
                r.priority,
                r.next_action,
                f"{r.migration_years} yrs / "
                + (
                    "High"
                    if r.migration_years >= 3
                    else "Moderate"
                    if r.migration_years >= 1
                    else "Low"
                ),
                JUSTIFICATION[r.priority],
            )
            for r in rows
        )
        if queue:
            actions.append(
                Table(
                    (
                        "Asset",
                        "Priority",
                        "Recommended upgrade or action",
                        "Lead / complexity",
                        "Business justification",
                    ),
                    queue,
                    f"{phase} actions",
                    6,
                )
            )
    return Section(
        "Prioritized migration roadmap",
        (
            "Scenario-based guidance for planning. Validate the scope, protocol, vendor support, "
            "dependencies, and rollback plans with asset owners before committing work.",
            "The complexity indicator uses the declared migration lead time as a proxy. "
            "Low corresponds to zero years, Moderate to one or two years, and High to three "
            "years or more. It does not estimate cost or engineering effort.",
        ),
        (Table(("Phase", "Uses", "Recommended next step"), tuple(phase_rows)), *actions),
    )


def _benchmark_section(
    title: str,
    suite: str,
    samples: int,
    payload: int,
    result: BenchmarkResult,
) -> Section:
    timings = tuple(
        (r.algorithm, r.operation, round(r.median_us, 3), round(r.p95_us, 3))
        for r in result.timings
    )
    bars = tuple(
        (f"{r.algorithm} / {r.operation}", round(r.median_us, 3)) for r in result.timings[:8]
    )
    payload_note = f" Requested synthetic payload was {payload} bytes." if payload else ""
    return Section(
        title,
        (
            f"{suite}. {samples} measured samples per operation after a warm-up.{payload_note}",
            *result.checks,
            "Operations play different roles. Use the observed timings and transfer sizes "
            "to plan an integration trial with realistic traffic and test failure handling.",
        ),
        (
            Table(("Algorithm", "Operation", "Median (us)", "P95 (us)"), timings, "Timing results"),
            Table(
                ("Algorithm", "Public artifact", "Bytes", "Encoding"),
                tuple((r.algorithm, r.artifact, r.bytes, r.encoding) for r in result.artifacts),
                "Public artifact sizes",
            ),
        ),
        Chart("Measured median latency for the first operations", "Microseconds", bars),
    )


def _experiment_section(run: Experiment) -> Section:
    outcomes = tuple(
        (bits, run.counts.get(bits, 0), round(run.probabilities.get(bits, 0) * 100, 5))
        for bits in sorted(run.counts.keys() | run.probabilities.keys())
    )
    bars = sorted(run.counts.items(), key=lambda item: (-item[1], item[0]))[:8]
    return Section(
        run.label,
        (
            run.interpretation,
            "The experiment illustrates a security concept using a bounded CPU simulation. "
            "Use it to explain the relationship to cryptographic planning.",
        ),
        (
            Table(("Parameter", "Value"), run.settings, "Run settings"),
            Table(
                ("State", "Sampled count", "Ideal probability (%)"), outcomes, "Measurement results"
            ),
        ),
        Chart("Most frequently sampled outcomes", "Shots", tuple(bars)),
    )


def _technical_kpis(
    kind: ReportType,
    benchmark: BenchmarkRun | None,
    hybrid: HybridRun | None,
    experiments: Sequence[Experiment],
) -> Table:
    if kind == ReportType.EXPERIMENT:
        return Table(
            ("Experiment", "Sampled shots", "Observed states"),
            tuple((r.label, sum(r.counts.values()), len(r.counts)) for r in experiments[:3]),
        )
    if kind == ReportType.HYBRID and hybrid:
        samples, result = hybrid
    elif benchmark:
        _, samples, _, result = benchmark
    else:
        raise ValueError("Run a cryptographic benchmark before exporting.")
    return Table(
        ("Measure", "Value"),
        (
            ("Samples per operation", samples),
            ("Measured operations", len(result.timings)),
            ("Public artifacts measured", len(result.artifacts)),
            ("Reported checks", len(result.checks)),
        ),
    )


def build_report(
    kind: ReportType,
    findings: list[Finding],
    horizon: int,
    source: str,
    *,
    organization: str = "",
    title: str = "",
    scope: str = "",
    benchmark: BenchmarkRun | None = None,
    hybrid: HybridRun | None = None,
    experiments: Sequence[Experiment] = (),
    generated_at: datetime | None = None,
) -> Report:
    if not isinstance(kind, ReportType):
        raise ValueError("Choose a supported report type.")
    if not 1 <= horizon <= 50 or len(findings) > MAX_ROWS:
        raise ValueError("The scenario or inventory is outside the reporting limits.")
    if any(row.scenario_years != horizon for row in findings):
        raise ValueError("Reassess the inventory using the selected scenario before exporting.")
    title = clean_metadata(title) or kind.value
    organization = clean_metadata(organization)
    assessment = kind in {
        ReportType.EXECUTIVE,
        ReportType.RISK,
        ReportType.ROADMAP,
        ReportType.INVENTORY,
        ReportType.COMPREHENSIVE,
    }
    technical = []
    if benchmark and kind in {ReportType.BENCHMARK, ReportType.COMPREHENSIVE}:
        technical.append(_benchmark_section("Benchmark results", *benchmark))
    if hybrid and kind in {ReportType.HYBRID, ReportType.COMPREHENSIVE}:
        samples, result = hybrid
        technical.append(
            _benchmark_section("Hybrid exchange results", "X25519 + ML-KEM-768", samples, 0, result)
        )
    if kind in {ReportType.EXPERIMENT, ReportType.COMPREHENSIVE}:
        technical.extend(_experiment_section(run) for run in experiments[:3])

    if assessment:
        summary, kpis, risks = _assessment_sections(findings, horizon)
        sections = [summary, kpis, risks]
        if kind in {
            ReportType.EXECUTIVE,
            ReportType.RISK,
            ReportType.ROADMAP,
            ReportType.COMPREHENSIVE,
        }:
            sections.append(_roadmap(findings))
        if kind in {ReportType.INVENTORY, ReportType.COMPREHENSIVE}:
            sections.append(_inventory_section(findings))
        if kind == ReportType.COMPREHENSIVE and len(technical) < 5:
            sections.append(
                Section(
                    "Lab evidence availability",
                    (
                        f"{len(technical)} of 5 lab evidence groups have results in this session. "
                        "Run the fundamentals, Shor, Grover, benchmark, or hybrid lab "
                        "to add its results.",
                    ),
                )
            )
    else:
        if not technical:
            raise ValueError("Run the corresponding experiment or benchmark before exporting.")
        sections = [
            Section(
                "Executive summary",
                (
                    technical[0].paragraphs[0],
                    "These lab results help scope further testing. Their settings and "
                    "measured outcomes are recorded with each experiment.",
                ),
            ),
            Section(
                "Key performance indicators",
                tables=(_technical_kpis(kind, benchmark, hybrid, experiments),),
            ),
            Section(
                "Prioritized recommendations",
                (
                    "First confirm the run settings, then repeat relevant checks under realistic "
                    "conditions before committing an integration or migration decision.",
                ),
            ),
        ]
    sections.extend(technical)
    limitations = []
    references = []
    if assessment:
        limitations.append(
            "The risk classifications reflect declared inventory and a hypothetical "
            "horizon. Confirm protocols, retention, and owners independently."
        )
        references.append(RISK_REFERENCE)
    if kind in {ReportType.BENCHMARK, ReportType.HYBRID, ReportType.COMPREHENSIVE}:
        limitations.append(
            "Timings reflect this runtime. The hybrid lab tests local key "
            "confirmation and has no authenticated network handshake."
        )
        references.extend((PQC_REFERENCE, *SIGNATURE_REFERENCES))
    if kind in {ReportType.EXPERIMENT, ReportType.COMPREHENSIVE}:
        limitations.append(
            "Ideal CPU simulations omit hardware noise and fault tolerance. "
            "Toy circuits do not model attacks on production encryption."
        )
        references.append(QUANTUM_REFERENCE)
    sections.extend(
        (
            Section("Technical limitations", tuple(limitations)),
            Section("References", tuple(references)),
        )
    )
    return Report(
        kind,
        title,
        organization,
        generated_at or datetime.now(UTC),
        source,
        horizon,
        tuple(sections),
        scope,
    )


def report_data(report: Report) -> dict:
    """Convert the selected data to a JSON-compatible representation."""
    return {
        **asdict(report),
        "generated_at": report.generated_at.isoformat(),
        "disclaimer": EDUCATIONAL,
    }
