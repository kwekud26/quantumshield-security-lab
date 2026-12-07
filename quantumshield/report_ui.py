"""Streamlit report builder and per-session report evidence."""

from dataclasses import replace
from datetime import UTC, datetime
from secrets import token_hex
from time import monotonic

import pandas as pd
import streamlit as st

from quantumshield.demo import DemoCapacityError, public_mode
from quantumshield.readiness import Finding
from quantumshield.report_exports import FORMATS, render_report
from quantumshield.reporting import EDUCATIONAL, MAX_METADATA_LENGTH, ReportType, build_report

_REPORT_REQUEST = "requested_report_type"
_REPORT_OUTPUT = "generated_report"
_REPORT_GENERATED_AT = "last_public_report"
_PUBLIC_REPORT_INTERVAL = 5
_PREVIEW_TIME = datetime(2000, 1, 1, tzinfo=UTC)


def request_report(kind: ReportType, navigation_key: str, reports_page: str) -> None:
    st.session_state[_REPORT_REQUEST] = kind
    st.session_state[navigation_key] = reports_page


def report_link(
    label: str, kind: ReportType, navigation_key: str, reports_page: str, *, primary: bool = False
) -> None:
    st.button(
        label,
        on_click=request_report,
        args=(kind, navigation_key, reports_page),
        type="primary" if primary else "secondary",
        icon=":material/description:",
    )


def report_builder(findings: list[Finding], horizon: int, source: str) -> None:
    st.subheader("Build a report")
    st.write("Choose a report and file format. Preview the content before creating the download.")
    st.caption(EDUCATIONAL)
    if public_mode():
        st.caption("Use fictional organization names and titles in the public demo.")
    if request := st.session_state.pop(_REPORT_REQUEST, None):
        st.session_state["report_type"] = request
    left, right = st.columns(2)
    kind = left.selectbox("Report type", tuple(ReportType), key="report_type")
    format_name = right.selectbox("File format", tuple(FORMATS))
    left, right = st.columns(2)
    organization = left.text_input("Organization name (optional)", max_chars=MAX_METADATA_LENGTH)
    title = right.text_input("Report title (optional)", max_chars=MAX_METADATA_LENGTH)
    try:
        report = build_report(
            kind,
            findings,
            horizon,
            source,
            organization=organization,
            title=title,
            benchmark=st.session_state.get("benchmark_result"),
            hybrid=st.session_state.get("hybrid_result"),
            experiments=tuple(st.session_state.get("experiment_results", {}).values()),
            generated_at=_PREVIEW_TIME,
        )
    except ValueError as error:
        st.session_state.pop(_REPORT_OUTPUT, None)
        st.info(str(error))
        return

    section_titles = [section.title for section in report.sections]
    selected = st.multiselect(
        "Sections to include",
        section_titles,
        default=section_titles,
        key=f"report_sections_{kind.name}_{'|'.join(section_titles)}",
        help="The report always includes its title, data source, creation time, and scope notice.",
    )
    report = replace(report, sections=tuple(s for s in report.sections if s.title in selected))
    if not selected:
        st.session_state.pop(_REPORT_OUTPUT, None)
        st.info("Choose at least one section to generate a report.")
        return

    with st.expander("Preview report contents"):
        st.text(report.title)
        st.caption(f"{report.source} · {report.horizon}-year scenario")
        first = report.sections[0]
        st.text(first.paragraphs[0] if first.paragraphs else first.title)
        if first.tables:
            table = first.tables[0]
            st.dataframe(pd.DataFrame(table.rows[:5], columns=table.headers), hide_index=True)
    st.caption(
        "PDF and Word include a readable selection from long tables. "
        "CSV and JSON include all rows of selected sections."
    )

    cached = st.session_state.get(_REPORT_OUTPUT)
    if cached and cached[:2] != (report, format_name):
        st.session_state.pop(_REPORT_OUTPUT)
        cached = None
    if st.button("Generate report", type="primary", icon=":material/description:"):
        now = monotonic()
        if public_mode() and (
            now - st.session_state.get(_REPORT_GENERATED_AT, -1e6) < _PUBLIC_REPORT_INTERVAL
        ):
            st.info(f"Wait {_PUBLIC_REPORT_INTERVAL} seconds between public report requests.")
        else:
            if public_mode():
                st.session_state[_REPORT_GENERATED_AT] = now
            try:
                with st.spinner("Preparing the report…"):
                    data = render_report(
                        replace(report, generated_at=datetime.now(UTC)), format_name
                    )
            except (ValueError, DemoCapacityError) as error:
                st.warning(str(error))
            else:
                cached = report, format_name, data, token_hex(16)
                st.session_state[_REPORT_OUTPUT] = cached
    if cached:
        suffix, mime = FORMATS[format_name]
        report_slug = kind.name.lower().replace("_", "-")
        st.success(f"{format_name} report ready.")
        st.download_button(
            f"Download {format_name} report",
            cached[2],
            f"quantumshield-{report_slug}-{cached[3]}.{suffix}",
            mime,
            icon=":material/download:",
            on_click="ignore",
        )
