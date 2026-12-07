"""Presentation and session controls for the executive workspace."""

from base64 import b64encode
from collections import Counter
from dataclasses import asdict
from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from quantumshield.dashboard import ROADMAP, executive_metrics, filter_findings, leadership_report
from quantumshield.demo import public_mode
from quantumshield.readiness import (
    ALGORITHMS,
    EXPOSURE,
    HARVEST_LEVELS,
    PRIORITIES,
    Finding,
    assess,
    export_findings,
    export_summary,
    parse_inventory,
    spreadsheet_text,
)
from quantumshield.report_ui import report_builder, report_link
from quantumshield.reporting import ReportType

ASSETS = Path(__file__).resolve().parent / "assets"
SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_inventory.csv"
NAV = "workspace_navigation"
EXECUTIVE = "Executive Overview"
LAB = "Quantum Computing Lab"
ALGORITHMS_PAGE = "Quantum Algorithms"
BENCHMARKS = "Cryptography Benchmarks"
HYBRID_PAGE = "Hybrid Key Establishment"
RISK = "Enterprise Risk Assessment"
ROADMAP_PAGE = "Migration Roadmap"
REPORTS = "Reports"
HELP = "Help & Documentation"
GUIDE = (
    (LAB, "Build a Bell pair", "Choose Bell pair. The chart should show only 00 and 11."),
    (
        ALGORITHMS_PAGE,
        "Compare the algorithms",
        "Factor 21 in Shor or try three Grover iterations.",
    ),
    (HYBRID_PAGE, "Run the hybrid exchange", "Run the experiment and review the tamper checks."),
    (
        RISK,
        "Compare risk scenarios",
        "Move the horizon from 10 to 25 years and compare the counts.",
    ),
    (REPORTS, "Take a report with you", "Download an executive summary or the detailed inventory."),
)

CHART_CONFIG = {"displaylogo": False, "scrollZoom": False}
RISK_COLUMNS = {
    "asset": "Asset",
    "owner": "Owner",
    "priority": "Priority",
    "harvest_risk": "Harvest risk",
    "algorithm": "Algorithm",
    "planning_margin_years": "Margin (years)",
    "next_action": "Suggested next action",
    "use": "Use",
    "exposure": "Exposure",
    "criticality": "Criticality",
    "status": "Status",
    "protection_years": "Retention (years)",
    "migration_years": "Lead time (years)",
    "score": "Score",
}


def brand() -> None:
    icon = b64encode((ASSETS / "mark.svg").read_bytes()).decode("ascii")
    st.html(
        f'<div class="qs-brand"><img src="data:image/svg+xml;base64,{icon}" alt="">'
        "<div><strong>QuantumShield</strong><span>Quantum resilience lab</span></div></div>"
    )


def go_to(page: str) -> None:
    st.session_state[NAV] = page


def start_guide() -> None:
    st.session_state["guide_active"] = True
    st.session_state.pop("guide_complete", None)
    go_to(GUIDE[0][0])


def finish_guide() -> None:
    st.session_state.pop("guide_active", None)
    st.session_state["guide_complete"] = True
    go_to(EXECUTIVE)


def guide(page: str) -> None:
    if not st.session_state.get("guide_active"):
        return
    if page not in {step[0] for step in GUIDE}:
        st.button(
            "Return to guided demo",
            icon=":material/arrow_forward:",
            on_click=go_to,
            args=(st.session_state.get("guide_page", GUIDE[0][0]),),
        )
        return
    position = next(index for index, step in enumerate(GUIDE) if step[0] == page)
    st.session_state["guide_page"] = page
    _, title, instruction = GUIDE[position]
    with st.container(border=True):
        st.progress(
            (position + 1) / len(GUIDE), text=f"Guided demo · {position + 1} of {len(GUIDE)}"
        )
        st.markdown(f"**{title}**")
        st.write(instruction)
        previous, forward, exit_control = st.columns(3)
        if position:
            previous.button("Previous step", on_click=go_to, args=(GUIDE[position - 1][0],))
        if position < len(GUIDE) - 1:
            forward.button(
                "Next step", type="primary", on_click=go_to, args=(GUIDE[position + 1][0],)
            )
        else:
            forward.button("Finish guide", type="primary", on_click=finish_guide)
        exit_control.button(
            "Exit guide", on_click=st.session_state.pop, args=("guide_active", None)
        )


def header(title: str, description: str, *, page: str | None = None) -> None:
    st.title(title)
    st.write(description)
    if page:
        guide(page)


def _inventory():
    if public_mode():
        return parse_inventory(SAMPLE.read_bytes())
    return st.session_state.get("validated_inventory") or parse_inventory(SAMPLE.read_bytes())


def _scenario() -> int:
    return st.session_state.get("assessment_horizon", 10)


def _save_horizon(widget: str) -> None:
    st.session_state["assessment_horizon"] = st.session_state[widget]


def _horizon(widget: str) -> int:
    return st.slider(
        "Hypothetical horizon (years)",
        1,
        50,
        _scenario(),
        key=widget,
        help="Years until a hypothetical quantum computer could decrypt legacy protection. "
        "This is a planning assumption.",
        on_change=_save_horizon,
        args=(widget,),
    )


def _source() -> str:
    return (
        "Uploaded inventory"
        if not public_mode() and st.session_state.get("validated_inventory")
        else "Synthetic inventory"
    )


def _cards(cards: list[tuple[str, str, str]]) -> None:
    elements = "".join(
        f'<div><dt>{escape(label)}</dt><dd class="qs-metric-value">{escape(value)}</dd>'
        f'<dd class="qs-metric-detail">{escape(detail)}</dd></div>'
        for label, value, detail in cards
    )
    st.html(f'<dl class="qs-metrics" aria-label="Assessment metrics">{elements}</dl>')


def executive_page() -> None:
    st.html(
        '<header class="qs-hero"><h1>Executive Overview</h1><p>See which systems need '
        "quantum-safe protection, compare migration scenarios, and explore how the "
        "underlying cryptography works.</p></header>"
    )
    if st.session_state.pop("guide_complete", False):
        st.success("Guided demo complete. You can revisit any lab from the workspace menu.")
    guided, inventory = st.columns(2)
    guided.button(
        "Start guided demo",
        icon=":material/play_arrow:",
        type="primary",
        on_click=start_guide,
        width="stretch",
    )
    inventory.button(
        "Open risk assessment",
        icon=":material/arrow_forward:",
        on_click=go_to,
        args=(RISK,),
        width="stretch",
    )
    report_link(
        "Download Comprehensive Security Report",
        ReportType.COMPREHENSIVE,
        NAV,
        REPORTS,
    )

    all_rows = assess(_inventory(), _scenario())
    with st.expander("Scenario and dashboard filters"):
        horizon = _horizon("executive_horizon")
        exposure, team = st.columns(2)
        chosen = exposure.selectbox(
            "Exposure", (None, *EXPOSURE), format_func=lambda value: value or "All exposure levels"
        )
        owner = team.selectbox(
            "Asset owner",
            (None, *sorted({row.owner for row in all_rows})),
            format_func=lambda value: value or "All owners",
        )
    findings = filter_findings(all_rows, owner, chosen)
    metrics = executive_metrics(findings)
    st.html(
        f'<p class="qs-context">{_source()} · {horizon}-year scenario · '
        f"{len(findings)} of {len(all_rows)} cryptographic uses shown</p>"
    )
    readiness = (
        f"{metrics.pq_deployed_uses / metrics.public_key_uses:.0%}"
        if metrics.public_key_uses
        else "—"
    )
    _cards(
        [
            ("Assets assessed", str(metrics.assets), "Distinct assets in this view"),
            (
                "Quantum-vulnerable assets",
                str(metrics.vulnerable_assets),
                "Legacy public-key protection",
            ),
            (
                "High-priority recommendations",
                str(metrics.high_priority_uses),
                "Urgent or High uses",
            ),
            (
                "Post-quantum readiness",
                readiness,
                f"{metrics.pq_deployed_uses} of {metrics.public_key_uses} public-key uses "
                "declared deployed",
            ),
            (
                "Harvest-now-decrypt-later exposure",
                str(metrics.harvest_exposed_assets),
                "Distinct assets with retention overlap",
            ),
        ]
    )
    if not findings:
        st.info("No inventory entries match both filters. Broaden the filters to see results.")
    else:
        _executive_charts(findings)
        st.subheader("Priority queue")
        urgent = [row for row in findings if row.priority == "Urgent"]
        if urgent:
            risk_table(urgent[:5], ("asset", "priority", "next_action"), height=218)
        else:
            st.info("This view has no urgent migration uses.")
    synopsis, csv_report = st.columns(2)
    synopsis.download_button(
        "Download executive summary",
        leadership_report(findings, horizon),
        "quantumshield-executive-summary.md",
        "text/markdown",
        icon=":material/download:",
        on_click="ignore",
        width="stretch",
    )
    csv_report.download_button(
        "Download filtered assessment",
        export_findings(findings),
        "quantumshield-filtered-assessment.csv",
        "text/csv",
        icon=":material/download:",
        on_click="ignore",
        width="stretch",
    )


def _executive_charts(findings: list[Finding]) -> None:
    distribution, heatmap = st.columns(2, gap="medium")
    algorithms = Counter(row.algorithm for row in findings)
    ranked = sorted(algorithms.items(), key=lambda item: (-item[1], item[0]))
    top = ranked[:7]
    if len(ranked) > len(top):
        top.append(("Other algorithms", sum(count for _, count in ranked[7:])))
    with distribution:
        with st.container(border=True):
            st.subheader("Cryptographic algorithm distribution")
            st.caption("Counts of inventoried uses. The seven most common algorithms are shown.")
            plot = px.bar(
                x=[count for _, count in top],
                y=[name for name, _ in top],
                orientation="h",
                labels={"x": "Uses", "y": ""},
            )
            plot.update_traces(marker_color="#4bd3c0")
            plot.update_yaxes(autorange="reversed", automargin=True)
            plot.update_layout(height=314, margin={"l": 8, "r": 16, "t": 8, "b": 8})
            st.plotly_chart(
                plot,
                config=CHART_CONFIG,
                alt="Cryptographic uses by algorithm. A data table follows the chart.",
            )
            with st.expander("View algorithm counts"):
                st.table(pd.DataFrame(ranked, columns=["Algorithm", "Uses"]), hide_index=True)
    with heatmap:
        with st.container(border=True):
            st.subheader("Migration priority heatmap")
            st.caption("Counts by exposure and priority. Larger counts use brighter cells.")
            cells = Counter((row.priority, row.exposure) for row in findings)
            matrix = [
                [cells[(priority, exposure)] for exposure in EXPOSURE] for priority in PRIORITIES
            ]
            grid = go.Figure(
                go.Heatmap(
                    z=matrix,
                    x=list(EXPOSURE),
                    y=list(PRIORITIES),
                    texttemplate="%{z}",
                    textfont={"size": 15, "color": "#f5fbff"},
                    showscale=False,
                    colorscale=[[0, "#192a3c"], [0.5, "#205660"], [1, "#25766a"]],
                    xgap=4,
                    ygap=4,
                    hovertemplate="%{y} · %{x}<br>%{z} uses<extra></extra>",
                    zmin=0,
                    zmax=max(1, max(map(max, matrix))),
                )
            )
            grid.update_yaxes(autorange="reversed", automargin=True)
            grid.update_layout(height=314, margin={"l": 8, "r": 8, "t": 8, "b": 8})
            st.plotly_chart(
                grid,
                config=CHART_CONFIG,
                alt="Migration priority counts for internal, partner, and public exposure. "
                "A data table follows.",
            )
            with st.expander("View heatmap counts"):
                counts = pd.DataFrame(matrix, columns=list(EXPOSURE))
                counts.insert(0, "Priority", PRIORITIES)
                st.table(counts, hide_index=True)


def risk_table(rows: list[Finding], columns: tuple[str, ...], *, height: int = 350) -> None:
    frame = pd.DataFrame([asdict(row) for row in rows], columns=list(Finding.__dataclass_fields__))
    for field in ("asset", "owner"):
        frame[field] = frame[field].map(spreadsheet_text)
    st.dataframe(
        frame,
        hide_index=True,
        height=height,
        column_order=columns,
        column_config=RISK_COLUMNS,
    )


def _download_sample(column=st) -> None:
    column.download_button(
        "Download sample inventory",
        SAMPLE.read_bytes(),
        "quantumshield-sample.csv",
        "text/csv",
        on_click="ignore",
        icon=":material/download:",
    )


def _local_inventory_controls() -> None:
    st.caption("The bundled inventory is fictional. Upload a UTF-8 CSV using the same columns.")
    generation = st.session_state.get("inventory_widget_version", 0)
    upload = st.file_uploader(
        "Inventory CSV",
        type="csv",
        max_upload_size=1,
        key=f"inventory_{generation}",
        help="The lab accepts up to 500 rows and 128 KiB.",
    )
    if upload is not None:
        try:
            validated = parse_inventory(upload.getvalue())
        except ValueError as error:
            st.error(f"{error} The last valid inventory is still active.")
        else:
            st.session_state["validated_inventory"] = validated
            st.success(f"Inventory accepted · {len(validated)} cryptographic uses.")
    download, reset = st.columns(2)
    _download_sample(download)
    if reset.button(
        "Reset to synthetic inventory",
        icon=":material/restart_alt:",
        disabled=upload is None and "validated_inventory" not in st.session_state,
    ):
        st.session_state.pop("validated_inventory", None)
        st.session_state["inventory_widget_version"] = generation + 1
        st.rerun()


def risk_page() -> None:
    header(
        RISK,
        "Review the cryptography your assets depend on and decide what to migrate first.",
        page=RISK,
    )
    st.info(
        "Harvest now, decrypt later means someone saves encrypted traffic today in the hope "
        "they can read it while the data is still sensitive."
    )
    with st.expander("Inventory and planning assumptions", expanded=True):
        horizon = _horizon("risk_horizon")
        if public_mode():
            st.caption("Public demo uses fictional assets only. Custom inventory upload is local.")
            _download_sample()
        else:
            _local_inventory_controls()
    findings = assess(_inventory(), horizon)
    metrics = executive_metrics(findings)
    st.caption(f"{_source()} · {len(findings)} cryptographic uses")
    _cards(
        [
            ("Distinct assets", str(metrics.assets), "Unique assets assessed"),
            (
                "Urgent migrations",
                str(sum(row.priority == "Urgent" for row in findings)),
                "Act now",
            ),
            (
                "Retention overlaps horizon",
                str(sum(row.harvest_risk == HARVEST_LEVELS[0] for row in findings)),
                "Cryptographic uses where captured data could still be sensitive",
            ),
            (
                "Discovery items",
                str(sum(row.priority == "Discover" for row in findings)),
                "Unknown protection",
            ),
        ]
    )
    first, second = st.columns(2)
    priority = first.selectbox("Filter by migration priority", ("All", *PRIORITIES))
    harvest = second.selectbox("Filter by harvest risk", ("All", *HARVEST_LEVELS))
    visible = [
        row
        for row in findings
        if (priority == "All" or row.priority == priority)
        and (harvest == "All" or row.harvest_risk == harvest)
    ]
    st.caption(
        f"Showing {len(visible)} of {len(findings)} uses. Downloads include the whole inventory."
    )
    if not visible:
        st.info("No results match these filters.")
    risk_table(visible, tuple(RISK_COLUMNS))
    with st.expander("View migration priority distribution"):
        counts = Counter(row.priority for row in findings)
        plot = px.bar(
            x=list(PRIORITIES),
            y=[counts[item] for item in PRIORITIES],
            labels={"x": "Migration priority", "y": "Uses"},
            text_auto=True,
        )
        plot.update_traces(marker_color="#4bd3c0")
        st.plotly_chart(plot, config=CHART_CONFIG, alt="Use counts by migration priority.")
    data, summary = st.columns(2)
    data.download_button(
        "Export assessment CSV",
        export_findings(findings),
        "quantumshield-assessment.csv",
        "text/csv",
        on_click="ignore",
        icon=":material/download:",
    )
    summary.download_button(
        "Export executive summary",
        export_summary(findings, horizon),
        "quantumshield-executive-summary.md",
        "text/markdown",
        on_click="ignore",
        icon=":material/download:",
    )
    risk_report, inventory_report = st.columns(2)
    with risk_report:
        report_link("Build risk assessment report", ReportType.RISK, NAV, REPORTS)
    with inventory_report:
        report_link("Build asset inventory report", ReportType.INVENTORY, NAV, REPORTS)
    with st.expander("Scoring and CSV schema"):
        st.write(
            "The planning margin is the horizon minus migration lead time and, for legacy key "
            "establishment, remaining confidentiality time. A margin of zero or less adds four "
            "points. A margin of one to three years adds two."
        )
        st.write(
            "Scores of 11 or higher are Urgent and 8–10 are High. Unknown algorithms require "
            "discovery. Validate declared post-quantum and hybrid deployments and check "
            "their classical fallbacks."
        )
        st.caption("Supported algorithm names")
        st.write(", ".join(ALGORITHMS))


def roadmap_page() -> None:
    header(ROADMAP_PAGE, "Turn current findings into work queues based on priority and ownership.")
    findings = assess(_inventory(), _scenario())
    st.caption(f"{_source()} · {_scenario()}-year scenario")
    st.write("These queues suggest what to do next. Assign dates after confirming vendor support.")
    owners = (None, *sorted({row.owner for row in findings}))
    owner = st.selectbox("Roadmap owner", owners, format_func=lambda value: value or "All owners")
    selected = filter_findings(findings, owner, None)
    for phase, priorities, action in ROADMAP:
        queue = [row for row in selected if row.priority in priorities]
        with st.expander(f"{phase} · {len(queue)} uses", expanded=phase == ROADMAP[0][0]):
            st.write(action)
            if queue:
                risk_table(
                    queue, ("asset", "owner", "priority", "planning_margin_years", "next_action")
                )
            else:
                st.info("There are no matching uses in this queue.")
    st.download_button(
        "Download prioritized work queue",
        export_findings(selected),
        "quantumshield-migration-roadmap.csv",
        "text/csv",
        icon=":material/download:",
        on_click="ignore",
    )
    report_link("Build migration roadmap report", ReportType.ROADMAP, NAV, REPORTS)


def reports_page() -> None:
    header(
        REPORTS,
        "Create shareable documents from the current assessment and this session's lab results.",
        page=REPORTS,
    )
    horizon = _scenario()
    findings = assess(_inventory(), horizon)
    st.caption(f"{_source()} · {horizon}-year scenario")
    report_builder(findings, horizon, _source())
    st.divider()
    with st.container(border=True):
        st.subheader("Assessment reports")
        st.write(
            "Share the executive summary or use the detailed CSV for planning with system owners."
        )
        executive, detail = st.columns(2)
        executive.download_button(
            "Download executive summary",
            leadership_report(findings, horizon),
            "quantumshield-executive-summary.md",
            "text/markdown",
            icon=":material/download:",
            on_click="ignore",
            width="stretch",
        )
        detail.download_button(
            "Download detailed assessment",
            export_findings(findings),
            "quantumshield-assessment.csv",
            "text/csv",
            icon=":material/download:",
            on_click="ignore",
            width="stretch",
        )
    with st.container(border=True):
        st.subheader("Benchmark results")
        benchmark = st.session_state.get("benchmark_result")
        if benchmark:
            suite, repeats, _, result = benchmark
            st.write(f"{suite} · {repeats} samples per operation")
            timings = pd.DataFrame([asdict(row) for row in result.timings])
            st.download_button(
                "Download latest benchmark timings",
                timings.to_csv(index=False),
                "quantumshield-benchmark.csv",
                "text/csv",
                icon=":material/download:",
                on_click="ignore",
            )
        else:
            st.write("Run a benchmark to export timing results from this machine.")
            st.button(
                "Open benchmarks",
                on_click=go_to,
                args=(BENCHMARKS,),
                icon=":material/arrow_forward:",
            )
        hybrid = st.session_state.get("hybrid_result")
        if hybrid:
            repeats, result = hybrid
            st.caption(f"Hybrid exchange · {repeats} samples per operation")
            st.download_button(
                "Download hybrid timings",
                pd.DataFrame([asdict(row) for row in result.timings]).to_csv(index=False),
                "quantumshield-hybrid.csv",
                "text/csv",
                icon=":material/download:",
                on_click="ignore",
            )


def help_page() -> None:
    header(HELP, "Learn the terms used in the lab and how to interpret each result.")
    st.button(
        "Start guided demo", type="primary", icon=":material/play_arrow:", on_click=start_guide
    )
    with st.expander("How to use the workspace", expanded=True):
        st.markdown(
            "1. Review the synthetic inventory in **Executive Overview**.\n"
            "2. Change the planning horizon in **Enterprise Risk Assessment**.\n"
            "3. Try the experiments in the lab and download your findings under **Reports**."
        )
    with st.expander("What do the security terms mean?"):
        st.markdown(
            "- **Quantum vulnerable** means the inventory declares a legacy public-key "
            "algorithm that a sufficiently capable quantum computer could affect.\n"
            "- **Post-quantum readiness** is the share of public-key uses in this view "
            "declared deployed on a supported post-quantum or hybrid method. Hardware, "
            "policy and fallback readiness require other evidence.\n"
            "- **Harvest now, decrypt later** means encrypted traffic could be saved today "
            "and decrypted later while the contents are still sensitive.\n"
            "- **Hybrid key establishment** combines two methods to agree on a shared secret."
        )
    with st.expander("How to read the experiments"):
        st.markdown(
            "**Quantum charts** compare ideal predictions with the results of repeated "
            "simulated measurements. **Benchmarks** compare time and size on this machine. "
            "**Executive scores** are triage indicators based on your selected assumptions."
        )
    with st.expander("Architecture and limitations"):
        st.markdown(
            "The app uses Qiskit Aer and tested cryptographic libraries. It binds to the local "
            "computer by default. The hybrid exchange runs in one process without TLS, and "
            "the risk assessment uses inventory declarations rather than a network scan. "
            "Chart data and investigation tables provide text alternatives to visual summaries."
        )
