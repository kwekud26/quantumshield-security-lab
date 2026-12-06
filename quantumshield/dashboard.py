"""Executive measures and migration work queues derived from an assessed inventory."""

from collections import Counter
from dataclasses import dataclass

from quantumshield.readiness import (
    HARVEST_LEVELS,
    HYBRID,
    STANDARDIZED_PQ,
    VULNERABLE,
    Finding,
    asset_count,
)

ROADMAP = (
    ("Act now", ("Urgent", "Discover"), "Assign owners and investigate unknown protection."),
    ("Schedule migration", ("High", "Plan"), "Set dates and validate vendor support."),
    ("Validate and monitor", ("Validate", "Monitor"), "Check fallbacks and retain evidence."),
)


@dataclass(frozen=True)
class ExecutiveMetrics:
    assets: int
    vulnerable_assets: int
    high_priority_uses: int
    pq_deployed_uses: int
    public_key_uses: int
    harvest_exposed_assets: int


def executive_metrics(findings: list[Finding]) -> ExecutiveMetrics:
    public_key = [row for row in findings if row.use in {"Key establishment", "Signature"}]
    protected = STANDARDIZED_PQ | {HYBRID}
    return ExecutiveMetrics(
        assets=asset_count(findings),
        vulnerable_assets=asset_count([row for row in findings if row.algorithm in VULNERABLE]),
        high_priority_uses=sum(row.priority in {"Urgent", "High"} for row in findings),
        pq_deployed_uses=sum(
            row.algorithm in protected and row.status == "Deployed" for row in public_key
        ),
        public_key_uses=len(public_key),
        harvest_exposed_assets=asset_count(
            [row for row in findings if row.harvest_risk == HARVEST_LEVELS[0]]
        ),
    )


def filter_findings(
    findings: list[Finding], owner: str | None, exposure: str | None
) -> list[Finding]:
    return [
        row
        for row in findings
        if (owner is None or row.owner == owner) and (exposure is None or row.exposure == exposure)
    ]


def leadership_report(findings: list[Finding], horizon: int) -> str:
    metrics = executive_metrics(findings)
    priorities = Counter(row.priority for row in findings)
    readiness = (
        f"{metrics.pq_deployed_uses}/{metrics.public_key_uses} declared deployed"
        if metrics.public_key_uses
        else "No public-key uses in this view"
    )
    return "\n".join(
        [
            "# QuantumShield executive summary",
            "",
            f"- Scenario horizon: {horizon} years",
            f"- Assets assessed: {metrics.assets}",
            f"- Quantum-vulnerable assets: {metrics.vulnerable_assets}",
            f"- High-priority migration uses: {metrics.high_priority_uses}",
            f"- Declared post-quantum readiness: {readiness}",
            f"- Assets with harvest exposure: {metrics.harvest_exposed_assets}",
            "",
            "## Migration work queues",
            "",
            *[
                f"- {phase}: {sum(priorities[p] for p in priorities_in_phase)} uses. {action}"
                for phase, priorities_in_phase, action in ROADMAP
            ],
            "",
            "Counts reflect the selected data and a hypothetical horizon.",
            "Validate inventories, operating controls, and classical fallbacks with system owners.",
            "",
        ]
    )
