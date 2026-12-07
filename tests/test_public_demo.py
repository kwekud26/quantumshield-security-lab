from pathlib import Path

import pytest
from qiskit import QuantumCircuit
from streamlit.testing.v1 import AppTest

from quantumshield.crypto_lab import run_benchmark, run_hybrid_benchmark
from quantumshield.demo import PUBLIC_LIMITS, PUBLIC_MODE_ENV, DemoCapacityError, compute_slot
from quantumshield.quantum import grover, simulate
from quantumshield.readiness import Asset
from quantumshield.workspace import (
    ALGORITHMS_PAGE,
    BENCHMARKS,
    EXECUTIVE,
    HELP,
    HYBRID_PAGE,
    LAB,
    REPORTS,
    RISK,
    ROADMAP_PAGE,
)

DEMO = Path(__file__).resolve().parents[1] / "public_demo.py"


def test_public_workload_bounds_are_enforced_on_the_server(monkeypatch):
    monkeypatch.setenv(PUBLIC_MODE_ENV, "1")
    with pytest.raises(ValueError, match="bounds"):
        simulate(QuantumCircuit(1), PUBLIC_LIMITS.shots + 1, 42)
    with pytest.raises(ValueError, match="4 bit"):
        grover("00000", 2)
    with pytest.raises(ValueError, match="0–5 iterations"):
        grover("000", 6)
    with pytest.raises(ValueError, match="8 samples"):
        run_benchmark("Classical primitives", 9, 4096)
    with pytest.raises(ValueError, match="16,384 payload"):
        run_benchmark("Classical primitives", 8, 16385)
    with pytest.raises(ValueError, match="8 samples"):
        run_hybrid_benchmark(9)


def test_public_compute_slot_releases_when_a_run_fails(monkeypatch):
    monkeypatch.setenv(PUBLIC_MODE_ENV, "1")
    with pytest.raises(ValueError, match="sample failure"), compute_slot():
        with pytest.raises(DemoCapacityError, match="busy"), compute_slot():
            pytest.fail("A second public workload should have been rejected.")
        raise ValueError("sample failure")
    with compute_slot():
        pass


def test_public_entrypoint_uses_only_bundled_data_and_all_pages_open(monkeypatch):
    monkeypatch.setenv(PUBLIC_MODE_ENV, "0")
    monkeypatch.setenv("OMP_NUM_THREADS", "1")
    monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")
    app = AppTest.from_file(str(DEMO), default_timeout=40).run()
    assert not app.exception
    assert app.sidebar.radio[0].value == EXECUTIVE
    app.session_state["validated_inventory"] = [
        Asset("Fixture", "Fixture team", "RSA", "Signature", "Internal", "Low", 0, 0, "Planned")
    ]
    for page in (LAB, ALGORITHMS_PAGE, BENCHMARKS, HYBRID_PAGE, RISK, ROADMAP_PAGE, REPORTS, HELP):
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, page
        assert app.title[0].value == page
        if page == LAB:
            assert app.slider[0].max == PUBLIC_LIMITS.shots
        if page == BENCHMARKS:
            assert app.slider[0].max == PUBLIC_LIMITS.benchmark_samples
            assert app.number_input[0].max == PUBLIC_LIMITS.benchmark_payload
        if page == RISK:
            assert not app.get("file_uploader")
            assert len(app.dataframe[0].value) == 121
            assert "Fixture" not in set(app.dataframe[0].value["asset"])
