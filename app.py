"""Streamlit entry point for QuantumShield."""

import platform
from dataclasses import asdict
from importlib.metadata import version
from math import asin, floor, pi, sqrt
from pathlib import Path
from threading import RLock

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import streamlit as st
from qiskit.quantum_info import Statevector

from quantumshield.crypto_lab import SUITES, run_benchmark
from quantumshield.quantum import (
    FUNDAMENTALS,
    GATES,
    MAX_SHOTS,
    PHASE_BITS,
    SHOR_CASES,
    Simulation,
    fundamentals,
    grover,
    grover_probability,
    interpret_shor,
    ry_from_degrees,
    shor_case,
    simulate,
)
from quantumshield.readiness import (
    ALGORITHMS,
    HARVEST_LEVELS,
    PRIORITIES,
    assess,
    asset_count,
    export_findings,
    export_summary,
    parse_inventory,
    spreadsheet_text,
)

SAMPLE = Path(__file__).resolve().parent / "data" / "sample_inventory.csv"
PLOT_LOCK = RLock()
COLORS = ["#36D4BE", "#87A9E8", "#FFBE74", "#CCACE9"]
RISK_COLORS = dict(
    zip(PRIORITIES, ("#FA8E97", "#FFBE74", "#EBDC92", "#BDACE9", "#36D4BE", "#87A9E8"), strict=True)
)


def home() -> None:
    st.title("QuantumShield")
    st.subheader("Quantum Computing and Post-Quantum Cryptography Security Lab")
    st.write(
        "Explore quantum circuits on your CPU, measure cryptographic trade-offs, "
        "and prioritize a post-quantum migration with a synthetic asset inventory."
    )
    st.divider()
    cols = st.columns(3)
    inventory = parse_inventory(SAMPLE.read_bytes())
    cols[0].metric("Quantum execution", "Local CPU", border=True)
    cols[1].metric("Post-quantum standards", "FIPS 203–205", border=True)
    cols[2].metric("Fictional assets", len({row.asset for row in inventory}), border=True)
    st.markdown(
        """
        ### Start with the question you want to answer

        | Lab | What to try |
        | --- | --- |
        | Fundamentals | Create a Bell pair and compare exact and sampled outcomes. |
        | Quantum algorithms | Recover factors of 21 or see how Grover overshoots its peak. |
        | Cryptography benchmarks | Compare signatures by latency and artifact size. |
        | Migration readiness | Run the sample inventory at two scenario horizons. |
        """
    )
    st.caption("Use the navigation to open a lab. All circuits and payloads are educational.")


def circuit_plot(result: Simulation) -> None:
    with st.expander("Circuit diagram", expanded=True), PLOT_LOCK:
        figure = result.measured.draw(output="mpl", style="iqp-dark", fold=18)
        try:
            st.pyplot(figure, width="content")
        finally:
            plt.close(figure)
    st.caption("Displayed bit strings put the highest-index classical bit on the left.")


def plot_measurement(result: Simulation, shots: int) -> None:
    states = set(result.probabilities) | set(result.counts)
    ranked = sorted(states, key=lambda bits: (-result.probabilities.get(bits, 0), bits))
    visible = sorted(ranked[:16])
    rows = [
        {
            "Outcome": bits,
            "Ideal": result.probabilities.get(bits, 0),
            "Sampled": result.counts.get(bits, 0) / shots,
        }
        for bits in visible
    ]
    if len(ranked) > 16:
        tail = ranked[16:]
        rows.append(
            {
                "Outcome": "Other",
                "Ideal": sum(result.probabilities.get(bits, 0) for bits in tail),
                "Sampled": sum(result.counts.get(bits, 0) for bits in tail) / shots,
            }
        )
    chart = px.bar(
        pd.DataFrame(rows),
        x="Outcome",
        y=["Ideal", "Sampled"],
        barmode="group",
        labels={"value": "Probability", "variable": "Distribution"},
        color_discrete_sequence=COLORS,
    )
    chart.update_xaxes(type="category")
    chart.update_yaxes(tickformat=".0%", range=[0, 1.04])
    st.plotly_chart(chart, width="stretch", config={"displaylogo": False})


def sampling_controls(key: str) -> tuple[int, int]:
    left, right = st.columns(2)
    shots = left.slider("Measurement shots", 128, MAX_SHOTS, 1024, step=128, key=f"{key}-shots")
    seed = right.number_input("Random seed", 0, 2**32 - 1, 42, key=f"{key}-seed")
    return shots, seed


def fundamentals_page() -> None:
    st.title("Quantum fundamentals")
    st.write(
        "A classical bit has a definite value of 0 or 1. A pure qubit state assigns "
        "complex amplitudes to both basis states. Measurement samples the squared "
        "magnitudes. Relative phase changes how amplitudes interfere under later gates."
    )
    st.caption(
        "Try the Bell pair first. Each run returns a pair of bits. The chart shows how often "
        "the two bits agree. Shots are repeated runs, and the seed lets you repeat a sample."
    )
    demo = st.segmented_control("Circuit", FUNDAMENTALS, default=FUNDAMENTALS[0], required=True)
    gate = st.selectbox("Gate", GATES, index=1) if demo == "Single qubit" else "Identity"
    if demo == "Single qubit":
        start = st.selectbox("Initial state", ("|0⟩", "|1⟩", "|+⟩"))
    elif demo == "CNOT":
        start = "|1⟩" if st.toggle("Initialize q₀ in |1⟩") else "|0⟩"
    else:
        start = "|0⟩"
    degrees = st.slider("Ry angle (degrees)", 0, 360, 90) if gate == "Ry" else 0
    basis = st.radio("Measurement basis", ("Z", "X"), horizontal=True)
    shots, seed = sampling_controls("fundamentals")
    prepared = fundamentals(demo, gate, start == "|1⟩", ry_from_degrees(degrees), start == "|+⟩")
    circuit = prepared.copy()
    if basis == "X":
        circuit.h(range(circuit.num_qubits))
    result = simulate(circuit, shots, seed)

    circuit_plot(result)
    plot_measurement(result, shots)
    amplitudes = [
        {"Basis state": bits, "Real": value.real, "Imaginary": value.imag}
        for bits, value in Statevector.from_instruction(prepared).to_dict().items()
    ]
    st.subheader("State before measurement basis change")
    st.dataframe(pd.DataFrame(amplitudes), hide_index=True)
    with st.expander("How the gates change the state"):
        st.markdown(
            """
            - **H** creates equal superposition from either computational basis state.
            - **X** swaps the two basis amplitudes. **Y** swaps them and applies phases.
            - **Z** flips the sign of the |1⟩ amplitude. An X-basis measurement can reveal
              relative phase when a state already has both amplitudes.
            - **CNOT** flips the target whenever the control is |1⟩. H followed by CNOT
              prepares the Bell pair (|00⟩ + |11⟩)/√2.
            - Each Bell qubit has a uniform marginal in Z. The joint outcomes agree.
              The state is entangled because it cannot be written as a product of two qubits.
            """
        )


@st.cache_data(max_entries=8, show_spinner="Simulating the phase-estimation circuit…")
def shor_simulation(number: int, shots: int, seed: int) -> Simulation:
    circuit, phase = shor_case(number)
    return simulate(circuit, shots, seed, phase)


def shor_page() -> None:
    st.subheader("Shor-style order finding")
    st.write(
        "This experiment looks for a repeating pattern in arithmetic. The pattern can "
        "reveal two numbers that multiply to the selected toy number."
    )
    st.write(
        "Phase estimation samples multiples of 1/r, where r is the order of a modulo N. "
        "A continued-fraction approximation proposes r. For a usable even r, "
        "gcd(aʳ⁄² ± 1, N) gives nontrivial factors."
    )
    number = st.selectbox("Toy composite N", tuple(SHOR_CASES))
    shots, seed = sampling_controls("shor")
    result = shor_simulation(number, shots, seed)
    phases = interpret_shor(number, result.counts)
    factors = next((row.factors for row in phases if row.factors), None)
    usable_shots = sum(row.shots for row in phases if row.factors)
    left, right = st.columns(2)
    factor_text = " × ".join(map(str, factors)) if factors else "No usable sample"
    left.metric(f"Factors of {number}", factor_text)
    right.metric("Shots yielding factors", f"{usable_shots / shots:.1%}")
    st.caption(
        f"Base {SHOR_CASES[number]} · {PHASE_BITS} phase qubits · "
        f"{result.measured.num_qubits - PHASE_BITS} work qubits"
    )
    circuit_plot(result)
    plot_measurement(result, shots)
    st.dataframe(
        pd.DataFrame([asdict(row) for row in phases]).rename(columns={"fraction": "Approx. phase"}),
        hide_index=True,
    )
    st.markdown(
        """
        **RSA connection.** Factoring an RSA modulus N = pq reveals p and q. Those factors
        determine λ(N), which enables computing the private exponent from the public exponent.
        The lab builds dense modular permutation matrices for 15 and 21. General Shor
        implementations require reversible modular arithmetic. Classical statevector memory
        grows as 2ⁿ, and production RSA factoring would require large fault-tolerant circuits.
        """
    )


def grover_page() -> None:
    st.subheader("Grover search")
    st.write(
        "Pick one entry in a short list and see how repeated quantum steps make it more "
        "likely to appear. Try too many steps and the chance falls again."
    )
    first, second, third = st.columns(3)
    qubits = first.slider("Search qubits", 2, 5, 3)
    size = 2**qubits
    target = second.number_input("Marked index", 0, size - 1, min(5, size - 1), key=f"m-{qubits}")
    iterations = third.slider("Grover iterations", 0, 8, 2)
    shots, seed = sampling_controls("grover")
    marked = format(target, f"0{qubits}b")
    st.caption(f"The oracle marks |{marked}⟩ in a search space of {size} states.")
    result = simulate(grover(marked, iterations), shots, seed)
    peak = floor(pi / (4 * asin(1 / sqrt(size))))
    left, middle, right = st.columns(3)
    left.metric("Classical worst-case checks", size)
    middle.metric("Grover first-peak oracle calls", peak)
    right.metric("Sampled target probability", f"{result.counts.get(marked, 0) / shots:.1%}")
    circuit_plot(result)
    plot_measurement(result, shots)
    curve = pd.DataFrame(
        {
            "Iterations": range(9),
            "Marked-state probability": [grover_probability(qubits, step) for step in range(9)],
        }
    )
    chart = px.line(
        curve,
        x="Iterations",
        y="Marked-state probability",
        markers=True,
        color_discrete_sequence=COLORS,
    )
    chart.add_vline(x=iterations, line_dash="dot", line_color=COLORS[2])
    chart.update_yaxes(tickformat=".0%", range=[0, 1.04])
    st.plotly_chart(chart, width="stretch", config={"displaylogo": False})
    st.write(
        "For one marked item, classical exhaustive search takes O(N) checks and idealized "
        "Grover search takes O(√N) oracle queries. For a k-bit key, this suggests a query "
        "scale of 2ᵏ⁄². Reversible cipher evaluation, error correction, and parallelization "
        "affect real resource estimates. This simulation measures only the toy circuit."
    )


def algorithms_page() -> None:
    st.title("Quantum algorithms")
    selection = st.segmented_control("Algorithm", ("Shor", "Grover"), default="Shor", required=True)
    if selection == "Shor":
        shor_page()
    else:
        grover_page()


def crypto_page() -> None:
    st.title("Cryptography benchmarks")
    st.write(
        "See how long each method takes on this computer and how many bytes it sends. "
        "Key establishment helps two parties agree on a secret. Signatures help a recipient "
        "check who signed a message and whether it changed."
    )
    with st.form("benchmark"):
        suite = st.selectbox("Benchmark suite", SUITES)
        left, right = st.columns(2)
        repeats = left.slider("Timed samples per operation", 3, 30, 12)
        payload = right.number_input("Payload bytes", 1, 65536, 4096, step=1)
        submitted = st.form_submit_button("Run benchmark", type="primary")
    if submitted:
        with st.spinner("Running cryptographic operations…"):
            st.session_state["benchmark_result"] = (
                suite,
                repeats,
                payload,
                run_benchmark(suite, repeats, payload),
            )
    if "benchmark_result" in st.session_state:
        suite, repeats, payload, result = st.session_state["benchmark_result"]
        st.subheader(suite)
        payload_note = "" if suite == "Key establishment" else f" · {payload:,} payload bytes"
        st.caption(f"{repeats} samples per operation{payload_note} · median and 95th percentile")
        timings = pd.DataFrame([asdict(row) for row in result.timings])
        chart = px.bar(
            timings,
            x="operation",
            y="median_us",
            color="algorithm",
            barmode="group",
            labels={"operation": "Operation", "median_us": "Median (µs)", "algorithm": "Algorithm"},
            color_discrete_sequence=COLORS,
        )
        if st.toggle("Use a logarithmic latency scale", key="benchmark_log"):
            chart.update_yaxes(type="log")
        st.plotly_chart(chart, width="stretch", config={"displaylogo": False})
        st.dataframe(timings.round(3), hide_index=True)
        st.subheader("Public artifacts")
        st.dataframe(pd.DataFrame([asdict(row) for row in result.artifacts]), hide_index=True)
        st.success(" ".join(result.checks))
        st.download_button(
            "Download timings CSV",
            timings.to_csv(index=False),
            "quantumshield-benchmark.csv",
            "text/csv",
            on_click="ignore",
        )
    with st.expander("Method and security context"):
        st.write(
            "Each operation gets one warm-up. Wall-clock timings include Python and library "
            "overhead. RSA public key size uses DER SPKI, while the other entries use raw "
            "bytes. Algorithms serve different roles and parameter sets vary in security "
            "strength. X25519 exchange and ML-KEM encapsulation have different interfaces."
        )
        st.caption(
            f"{platform.system()} {platform.machine()} · Python {platform.python_version()} · "
            f"cryptography {version('cryptography')} · pqcrypto {version('pqcrypto')}"
        )
        st.write(
            "The hybrid example combines one classical and one post-quantum secret. "
            "Two simulated peers prove they derived the same key by opening a test message. "
            "The lab uses no network handshake or peer authentication."
        )


def readiness_page() -> None:
    st.title("Migration readiness")
    st.write(
        "Identify which systems to review first. Harvest now, decrypt later describes "
        "someone saving encrypted traffic today in the hope they can read it later. "
        "Change the hypothetical horizon to see which data might still need protection."
    )
    sample = SAMPLE.read_bytes()
    st.download_button(
        "Download sample inventory",
        sample,
        "quantumshield-sample.csv",
        "text/csv",
        on_click="ignore",
    )
    upload = st.file_uploader("Inventory CSV", type="csv", max_upload_size=1)
    scenario = st.slider("Years until the hypothetical quantum capability", 1, 50, 10)
    try:
        assets = parse_inventory(upload.getvalue() if upload is not None else sample)
    except ValueError as error:
        st.error(str(error))
    else:
        findings = assess(assets, scenario)
        left, middle, right, last = st.columns(4)
        left.metric("Distinct assets", asset_count(findings), border=True)
        middle.metric(
            "Urgent migrations", sum(row.priority == "Urgent" for row in findings), border=True
        )
        overlap = sum(row.harvest_risk == HARVEST_LEVELS[0] for row in findings)
        right.metric("Retention overlaps horizon", overlap, border=True)
        last.metric(
            "Discovery items", sum(row.priority == "Discover" for row in findings), border=True
        )
        st.caption(
            "Showing uploaded inventory." if upload is not None else "Showing fictional assets."
        )
        frame = pd.DataFrame([asdict(row) for row in findings])
        chart_data = frame.groupby("priority").size().reindex(PRIORITIES, fill_value=0)
        chart = px.bar(
            chart_data.rename("Uses").reset_index(),
            x="priority",
            y="Uses",
            color="priority",
            color_discrete_map=RISK_COLORS,
            labels={"priority": "Migration priority"},
        )
        chart.update_layout(showlegend=False, height=260, margin={"t": 16, "b": 10})
        st.plotly_chart(chart, width="stretch", config={"displaylogo": False})
        first, second = st.columns(2)
        priority = first.selectbox("Filter by migration priority", ("All", *PRIORITIES))
        harvest = second.selectbox("Filter by harvest risk", ("All", *HARVEST_LEVELS))
        visible = frame
        if priority != "All":
            visible = visible.loc[visible["priority"] == priority]
        if harvest != "All":
            visible = visible.loc[visible["harvest_risk"] == harvest]
        st.caption(
            f"Showing {len(visible)} of {len(frame)} cryptographic uses. Exports include all rows."
        )
        st.dataframe(
            visible.assign(
                asset=visible["asset"].map(spreadsheet_text),
                owner=visible["owner"].map(spreadsheet_text),
            ),
            hide_index=True,
            height=360,
            column_order=(
                "asset",
                "priority",
                "harvest_risk",
                "algorithm",
                "planning_margin_years",
                "next_action",
                "owner",
                "use",
                "exposure",
                "criticality",
                "status",
                "protection_years",
                "migration_years",
                "score",
            ),
            column_config={
                "harvest_risk": "Harvest risk",
                "planning_margin_years": "Margin (years)",
                "next_action": "Suggested next action",
            },
        )
        detail, summary = st.columns(2)
        detail.download_button(
            "Export assessment CSV",
            export_findings(findings),
            "quantumshield-assessment.csv",
            "text/csv",
            on_click="ignore",
        )
        summary.download_button(
            "Export executive summary",
            export_summary(findings, scenario),
            "quantumshield-executive-summary.md",
            "text/markdown",
            on_click="ignore",
        )
    with st.expander("Scoring and CSV schema"):
        st.write(
            "Legacy key establishment uses horizon minus protection lifetime and migration lead "
            "time. Signature planning uses horizon minus migration lead time. A nonpositive "
            "margin adds four points and a margin of one to three years adds two. Exposure, "
            "criticality and migration status add points to the legacy baseline of four."
        )
        st.write(
            "Scores of 11 or higher are Urgent. Scores of 8–10 are High. Lower legacy scores "
            "are Plan. Unknown algorithms enter Discover. Standardized PQ entries enter "
            "Validate, and supported symmetric primitives enter Monitor."
        )
        st.write(
            "Retention overlaps the horizon when traffic captured today could still be sensitive "
            "at the scenario date. The migration window closes when retention plus migration "
            "time reaches that date. Review unknown methods and check whether protected systems "
            "can fall back to classical methods."
        )
        st.caption("Supported algorithm names")
        st.write(", ".join(ALGORITHMS))


def main() -> None:
    st.set_page_config(page_title="QuantumShield", page_icon="⚛️", layout="wide")
    with st.sidebar:
        st.header("QuantumShield")
        pages = {
            "Overview": home,
            "Fundamentals": fundamentals_page,
            "Quantum algorithms": algorithms_page,
            "Cryptography benchmarks": crypto_page,
            "Migration readiness": readiness_page,
        }
        page = st.radio("Lab navigation", tuple(pages))
        st.divider()
        st.caption("Local simulation · Synthetic data")
    pages[page]()


if __name__ == "__main__":
    main()
