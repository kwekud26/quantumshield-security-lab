import pytest

from quantumshield.quantum import (
    fundamentals,
    grover,
    grover_probability,
    interpret_shor,
    shor_case,
    simulate,
)


def test_bell_joint_distribution_and_seed():
    circuit = fundamentals("Bell pair", "Identity", False, 0)
    first = simulate(circuit, 256, 7)
    second = simulate(circuit, 256, 7)
    assert first.probabilities == pytest.approx({"00": 0.5, "11": 0.5})
    assert first.counts == second.counts
    assert set(first.counts) == {"00", "11"}
    assert sum(first.counts.values()) == 256


@pytest.mark.parametrize("gate,expected", [("Pauli X", "1"), ("Pauli Y", "1"), ("Pauli Z", "0")])
def test_pauli_measurement(gate, expected):
    result = simulate(fundamentals("Single qubit", gate, False, 0), 32, 7)
    assert result.counts == {expected: 32}


def test_cnot_bit_order_and_shot_bounds():
    controlled = fundamentals("CNOT", "Identity", True, 0)
    assert simulate(controlled, 32, 7).counts == {"11": 32}
    with pytest.raises(ValueError, match="bounds"):
        simulate(controlled, 4097, 7)


def test_x_basis_exposes_relative_phase():
    phase_flip = fundamentals("Single qubit", "Pauli Z", False, 0, start_plus=True)
    assert simulate(phase_flip, 32, 7).probabilities == pytest.approx({"0": 0.5, "1": 0.5})
    phase_flip.h(0)
    assert simulate(phase_flip, 32, 7).counts == {"1": 32}


@pytest.mark.parametrize("target,iterations", [("01", 1), ("101", 0), ("00110", 4), ("101", 5)])
def test_grover_exact_probability_for_marked_state(target, iterations):
    result = simulate(grover(target, iterations), 512, 42)
    assert result.probabilities.get(target, 0) == pytest.approx(
        grover_probability(len(target), iterations), abs=1e-12
    )
    if iterations == 1:
        assert result.counts == {target: 512}


@pytest.mark.parametrize("number,factors,order", [(15, (3, 5), 4), (21, (3, 7), 6)])
def test_shor_phase_samples_recover_factors(number, factors, order):
    circuit, readout = shor_case(number)
    runs = simulate(circuit, 256, 42, readout)
    rows = interpret_shor(number, runs.counts)
    assert any(row.factors == factors and row.order == order for row in rows)
    zero_phase = next(row for row in rows if int(row.bits, 2) == 0)
    assert zero_phase.order is None and zero_phase.factors is None
    assert sum(row.shots for row in rows) == 256


def test_shor_accepts_only_fixed_examples():
    with pytest.raises(ValueError, match="fixed"):
        shor_case(35)


def test_shor_rejects_nonminimal_order_candidate():
    row = interpret_shor(21, {"00010101": 1})[0]
    assert row.fraction == "1/12"
    assert row.order is None
