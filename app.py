"""Streamlit entry point for QuantumShield."""

import platform
from dataclasses import asdict
from importlib.metadata import version
from math import asin, floor, pi, sqrt
from threading import RLock
from time import monotonic

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import streamlit as st
from qiskit.quantum_info import Statevector

from quantumshield.crypto_lab import HYBRID, SUITES, run_benchmark, run_hybrid_benchmark
from quantumshield.demo import (
    BENCHMARK_COOLDOWN_SECONDS,
    DemoCapacityError,
    public_mode,
    workload_limits,
)
from quantumshield.quantum import (
    FUNDAMENTALS,
    GATES,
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
from quantumshield.report_ui import raw_data_download, report_link
from quantumshield.reporting import Cell, Experiment, ReportType, Table
from quantumshield.workspace import (
    ALGORITHMS_PAGE,
    ASSETS,
    BENCHMARKS,
    CHART_CONFIG,
    EXECUTIVE,
    HELP,
    HYBRID_PAGE,
    LAB,
    NAV,
    REPORTS,
    RISK,
    ROADMAP_PAGE,
    brand,
    executive_page,
    guide,
    header,
    help_page,
    reports_page,
    risk_page,
    roadmap_page,
)

PLOT_LOCK = RLock()
COLORS = ["#36D4BE", "#87A9E8", "#FFBE74", "#CCACE9"]


def experiment_report(
    label: str, result: Simulation, settings: tuple[tuple[str, Cell], ...], interpretation: str
) -> None:
    runs = st.session_state.setdefault("experiment_results", {})
    runs[label] = Experiment(label, settings, result.counts, result.probabilities, interpretation)
    report_link("Build quantum experiment report", ReportType.EXPERIMENT, NAV, REPORTS)


def circuit_plot(result: Simulation) -> None:
    with st.expander("Circuit diagram", expanded=True), PLOT_LOCK:
        figure = result.measured.draw(output="mpl", style="iqp-dark", fold=18)
        try:
            st.pyplot(
                figure,
                width="content",
                alt=f"Circuit diagram for {result.measured.num_qubits} qubits. "
                "A text version follows.",
            )
        finally:
            plt.close(figure)
    st.caption("Displayed bit strings put the highest-index classical bit on the left.")
    with st.expander("Read the circuit as text"):
        st.code(str(result.measured.draw(output="text", fold=72)), language=None)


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
    st.plotly_chart(
        chart,
        width="stretch",
        config=CHART_CONFIG,
        alt="Ideal and observed outcome probabilities. A table follows.",
    )
    with st.expander("View measurement data"):
        st.table(pd.DataFrame(rows), hide_index=True)


def sampling_controls(key: str) -> tuple[int, int]:
    left, right = st.columns(2)
    shots = left.slider(
        "Measurement shots",
        128,
        workload_limits().shots,
        1024,
        step=128,
        key=f"{key}-shots",
        help="How many times the circuit is run and measured.",
    )
    seed = right.number_input(
        "Random seed",
        0,
        2**32 - 1,
        42,
        key=f"{key}-seed",
        help="Repeat the same settings and seed to reproduce the sample.",
    )
    return shots, seed


def fundamentals_page() -> None:
    header(
        LAB,
        "A classical bit has a definite value of 0 or 1. A pure qubit state assigns "
        "complex amplitudes to both basis states. Measurement samples the squared "
        "magnitudes. Relative phase changes how amplitudes interfere under later gates.",
        page=LAB,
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

    experiment_report(
        "Quantum fundamentals",
        result,
        (
            ("Circuit", demo),
            ("Gate", gate),
            ("Initial state", start.replace("⟩", ">")),
            ("Ry angle (degrees)", degrees),
            ("Basis", basis),
            ("Shots", shots),
            ("Seed", seed),
        ),
        "The table compares sampled outcomes with ideal probabilities for the selected gates "
        "and measurement basis.",
    )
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
    factor_text = " × ".join(map(str, factors)) if factors else "No usable sample"
    experiment_report(
        "Shor order finding",
        result,
        (
            ("Toy composite", number),
            ("Base", SHOR_CASES[number]),
            ("Shots", shots),
            ("Seed", seed),
            ("Factors", factor_text.replace(" × ", " x ")),
            ("Usable shots (%)", round(100 * usable_shots / shots, 2)),
        ),
        "Recovering factors of a toy composite illustrates why published RSA moduli depend "
        "on the difficulty of factoring large numbers.",
    )
    left, right = st.columns(2)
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
    limits = workload_limits()
    qubits = first.slider("Search qubits", 2, limits.grover_qubits, 3)
    size = 2**qubits
    target = second.number_input("Marked index", 0, size - 1, min(5, size - 1), key=f"m-{qubits}")
    iterations = third.slider("Grover iterations", 0, limits.grover_iterations, 2)
    shots, seed = sampling_controls("grover")
    marked = format(target, f"0{qubits}b")
    st.caption(f"The oracle marks |{marked}⟩ in a search space of {size} states.")
    result = simulate(grover(marked, iterations), shots, seed)
    experiment_report(
        "Grover search",
        result,
        (
            ("Search qubits", qubits),
            ("Marked state", marked),
            ("Iterations", iterations),
            ("Shots", shots),
            ("Seed", seed),
            (
                "Sampled target probability (%)",
                round(100 * result.counts.get(marked, 0) / shots, 2),
            ),
            (
                "Ideal target probability (%)",
                round(100 * grover_probability(qubits, iterations), 2),
            ),
        ),
        "Grover amplifies a marked outcome. Continuing past the best number of steps may "
        "reduce the chance of observing it.",
    )
    peak = floor(pi / (4 * asin(1 / sqrt(size))))
    left, middle, right = st.columns(3)
    left.metric("Classical worst-case checks", size)
    middle.metric("Grover first-peak oracle calls", peak)
    right.metric("Sampled target probability", f"{result.counts.get(marked, 0) / shots:.1%}")
    circuit_plot(result)
    plot_measurement(result, shots)
    curve = pd.DataFrame(
        {
            "Iterations": range(limits.grover_iterations + 1),
            "Marked-state probability": [
                grover_probability(qubits, step) for step in range(limits.grover_iterations + 1)
            ],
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
    st.plotly_chart(
        chart,
        width="stretch",
        config=CHART_CONFIG,
        alt="Grover's predicted probability by iteration. A data table follows.",
    )
    with st.expander("View Grover iteration data"):
        st.table(curve, hide_index=True)
    st.write(
        "For one marked item, classical exhaustive search takes O(N) checks and idealized "
        "Grover search takes O(√N) oracle queries. For a k-bit key, this suggests a query "
        "scale of 2ᵏ⁄². Reversible cipher evaluation, error correction, and parallelization "
        "affect real resource estimates. This simulation measures only the toy circuit."
    )


def algorithms_page() -> None:
    header(
        ALGORITHMS_PAGE,
        "Run small demonstrations of two ideas that shape quantum security planning.",
        page=ALGORITHMS_PAGE,
    )
    selection = st.segmented_control("Algorithm", ("Shor", "Grover"), default="Shor", required=True)
    if selection == "Shor":
        shor_page()
    else:
        grover_page()


def benchmark_ready() -> bool:
    if not public_mode():
        return True
    now = monotonic()
    previous = st.session_state.get("last_public_benchmark")
    if previous is not None and now - previous < BENCHMARK_COOLDOWN_SECONDS:
        st.warning(f"Wait {BENCHMARK_COOLDOWN_SECONDS} seconds between public benchmark attempts.")
        return False
    st.session_state["last_public_benchmark"] = now
    return True


def crypto_page() -> None:
    header(
        BENCHMARKS,
        "See how long each method takes on this computer and how many bytes it sends. "
        "Key establishment helps two parties agree on a secret. Signatures help a recipient "
        "check who signed a message and whether it changed.",
        page=BENCHMARKS,
    )
    limits = workload_limits()
    with st.form("benchmark"):
        suite = st.selectbox("Benchmark suite", SUITES)
        left, right = st.columns(2)
        repeats = left.slider(
            "Timed samples per operation",
            3,
            limits.benchmark_samples,
            min(12, limits.benchmark_samples),
        )
        payload = right.number_input("Payload bytes", 1, limits.benchmark_payload, 4096, step=1)
        submitted = st.form_submit_button(
            "Run benchmark", type="primary", icon=":material/play_arrow:"
        )
    if submitted and benchmark_ready():
        with st.spinner("Running cryptographic operations…"):
            st.session_state["benchmark_result"] = (
                suite,
                repeats,
                payload,
                run_benchmark(suite, repeats, payload),
            )
    if latest := st.session_state.get("benchmark_result"):
        render_benchmark_result(*latest, "benchmark_log")
        report_link("Build benchmark report", ReportType.BENCHMARK, NAV, REPORTS)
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


def render_benchmark_result(suite, repeats, payload, result, log_key):
    st.subheader(suite)
    payload_note = "" if suite in {"Key establishment", HYBRID} else f" · {payload:,} payload bytes"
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
    if st.toggle("Use a logarithmic latency scale", key=log_key):
        chart.update_yaxes(type="log")
    st.plotly_chart(
        chart,
        width="stretch",
        config=CHART_CONFIG,
        alt="Median operation timings. Exact values follow in a table.",
    )
    st.dataframe(timings.round(3), hide_index=True)
    st.subheader("Public artifacts")
    st.dataframe(pd.DataFrame([asdict(row) for row in result.artifacts]), hide_index=True)
    st.success(" ".join(result.checks))
    dataset = "hybrid timing" if suite == HYBRID else "benchmark timing"
    slug = "hybrid" if suite == HYBRID else "benchmark"
    raw_data_download(
        dataset,
        slug,
        Table(tuple(timings.columns), tuple(timings.itertuples(index=False, name=None))),
        {"suite": suite, "samples_per_operation": repeats, "payload_bytes": payload or None},
    )


def hybrid_page() -> None:
    header(
        HYBRID_PAGE,
        "See how a classical exchange and a post-quantum exchange can work together.",
        page=HYBRID_PAGE,
    )
    st.info(
        "Run the experiment to see two simulated peers derive a matching key. "
        "The lab then changes each public component to check that the original message "
        "cannot be opened with the resulting key."
    )
    maximum = workload_limits().benchmark_samples
    with st.form("hybrid_form"):
        repeats = st.slider(
            "Hybrid timing samples",
            3,
            maximum,
            min(12, maximum),
            help="Each timed operation has one warm-up before these samples.",
        )
        submitted = st.form_submit_button("Run hybrid exchange", type="primary")
    if submitted and benchmark_ready():
        try:
            with st.spinner("Exchanging public shares and checking the resulting keys…"):
                st.session_state["hybrid_result"] = repeats, run_hybrid_benchmark(repeats)
        except DemoCapacityError:
            raise
        except (RuntimeError, ValueError):
            st.error("The hybrid exchange could not be verified. Run it again to retry.")
    latest = st.session_state.get("hybrid_result")
    if latest:
        samples, result = latest
        render_benchmark_result(HYBRID, samples, 0, result, "hybrid_log")
        report_link("Build hybrid exchange report", ReportType.HYBRID, NAV, REPORTS)
        st.write(
            "These byte counts help evaluate how an exchange could affect bandwidth. "
            "Real deployments also need an authenticated protocol and interoperability testing."
        )
    with st.expander("What the hybrid experiment does"):
        st.markdown(
            "1. The initiator prepares an X25519 share and an ML-KEM public key.\n"
            "2. The responder sends its own X25519 share and an ML-KEM ciphertext.\n"
            "3. Each peer derives the same key from both secrets and the exchange transcript.\n"
            "4. A synthetic encrypted message confirms the match. This is a local lab exchange."
        )


def main() -> None:
    st.set_page_config(
        page_title="QuantumShield",
        page_icon=str(ASSETS / "mark.svg"),
        layout="wide",
        initial_sidebar_state="auto",
    )
    st.html(ASSETS / "workspace.css")
    pages = {
        EXECUTIVE: executive_page,
        LAB: fundamentals_page,
        ALGORITHMS_PAGE: algorithms_page,
        BENCHMARKS: crypto_page,
        HYBRID_PAGE: hybrid_page,
        RISK: risk_page,
        ROADMAP_PAGE: roadmap_page,
        REPORTS: reports_page,
        HELP: help_page,
    }
    with st.sidebar:
        brand()
        page = st.radio("Workspace navigation", tuple(pages), key=NAV)
        st.divider()
        if public_mode():
            st.caption("Public demo · Synthetic data only")
        else:
            st.caption("Local simulations · Synthetic data available")
    if page == EXECUTIVE:
        guide(page)
    try:
        pages[page]()
    except DemoCapacityError as error:
        st.warning(str(error))
        st.button("Retry experiment")


if __name__ == "__main__":
    main()
