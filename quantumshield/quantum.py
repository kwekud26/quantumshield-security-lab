"""Bounded circuits and ideal CPU simulation for the learning modules."""

from dataclasses import dataclass
from fractions import Fraction
from math import asin, gcd, pi, sin

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.equivalence_library import SessionEquivalenceLibrary
from qiskit.circuit.library import QFTGate, UnitaryGate
from qiskit.quantum_info import Statevector
from qiskit.transpiler import PassManager
from qiskit.transpiler.passes import BasisTranslator, UnrollCustomDefinitions
from qiskit_aer import AerSimulator

from quantumshield.demo import LOCAL_LIMITS, compute_slot, workload_limits

FUNDAMENTALS = ("Single qubit", "CNOT", "Bell pair")
GATES = ("Identity", "Hadamard", "Pauli X", "Pauli Y", "Pauli Z", "Ry")
SHOR_CASES = {15: 2, 21: 2}
PHASE_BITS = 8
MAX_SHOTS = LOCAL_LIMITS.shots


@dataclass(frozen=True)
class Simulation:
    counts: dict[str, int]
    probabilities: dict[str, float]
    measured: QuantumCircuit


def fundamentals(
    demo: str, gate: str, start_one: bool, angle: float, start_plus: bool = False
) -> QuantumCircuit:
    if demo not in FUNDAMENTALS or gate not in GATES:
        raise ValueError("Unknown demonstration or gate.")
    circuit = QuantumCircuit(1 if demo == "Single qubit" else 2)
    if start_one and demo != "Bell pair":
        circuit.x(0)
    if demo == "Bell pair":
        circuit.h(0)
    if demo != "Single qubit":
        circuit.cx(0, 1)
        return circuit
    if start_plus:
        circuit.h(0)
    if gate == "Ry":
        circuit.ry(angle, 0)
    else:
        standard_gates = {
            "Identity": circuit.id,
            "Hadamard": circuit.h,
            "Pauli X": circuit.x,
            "Pauli Y": circuit.y,
            "Pauli Z": circuit.z,
        }
        standard_gates[gate](0)
    return circuit


def simulate(
    circuit: QuantumCircuit,
    shots: int,
    seed: int,
    readout: tuple[int, ...] | None = None,
) -> Simulation:
    if not 1 <= shots <= workload_limits().shots or not 0 <= seed < 2**32:
        raise ValueError("Shots or seed are outside the simulator bounds.")
    if circuit.num_clbits or not 1 <= circuit.num_qubits <= 13:
        raise ValueError("Expected a measurement-free circuit of up to 13 qubits.")
    qubits = tuple(range(circuit.num_qubits)) if readout is None else readout
    measured = QuantumCircuit(circuit.num_qubits, len(qubits))
    measured.compose(circuit, inplace=True)
    measured.measure(list(qubits), list(range(len(qubits))))
    with compute_slot():
        exact = Statevector.from_instruction(circuit).probabilities_dict(qargs=list(qubits))
        probabilities = {bits: float(p) for bits, p in exact.items() if p > 1e-12}
        backend = AerSimulator(method="statevector", max_parallel_threads=1)
        # The ideal simulator has all-to-all connectivity and only needs gate lowering.
        basis = sorted(backend.operation_names)
        compiled = PassManager(
            [
                UnrollCustomDefinitions(SessionEquivalenceLibrary, basis_gates=basis),
                BasisTranslator(SessionEquivalenceLibrary, basis),
            ]
        ).run(measured)
        counts = backend.run(compiled, shots=shots, seed_simulator=seed).result().get_counts()
    return Simulation(dict(counts), probabilities, measured)


def grover_probability(qubits: int, iterations: int) -> float:
    """Ideal marked-state probability for one match in a uniform search space."""
    theta = asin(1 / np.sqrt(2**qubits))
    return sin((2 * iterations + 1) * theta) ** 2


def _phase_flip(circuit: QuantumCircuit) -> None:
    target = circuit.num_qubits - 1
    circuit.h(target)
    circuit.mcx(list(range(target)), target)
    circuit.h(target)


def grover(marked: str, iterations: int) -> QuantumCircuit:
    qubits = len(marked)
    limits = workload_limits()
    if (
        not 2 <= qubits <= limits.grover_qubits
        or set(marked) - {"0", "1"}
        or not 0 <= iterations <= limits.grover_iterations
    ):
        raise ValueError(
            f"Choose a 2–{limits.grover_qubits} bit target "
            f"and 0–{limits.grover_iterations} iterations."
        )
    oracle = QuantumCircuit(qubits, name="Mark " + marked)
    zero_positions = [qubit for qubit, bit in enumerate(reversed(marked)) if bit == "0"]
    if zero_positions:
        oracle.x(zero_positions)
    _phase_flip(oracle)
    if zero_positions:
        oracle.x(zero_positions)

    diffusion = QuantumCircuit(qubits, name="Diffuse")
    diffusion.h(range(qubits))
    diffusion.x(range(qubits))
    _phase_flip(diffusion)
    diffusion.x(range(qubits))
    diffusion.h(range(qubits))

    circuit = QuantumCircuit(qubits)
    circuit.h(range(qubits))
    for _ in range(iterations):
        circuit.append(oracle.to_gate(), range(qubits))
        circuit.append(diffusion.to_gate(), range(qubits))
    return circuit


def shor_case(number: int) -> tuple[QuantumCircuit, tuple[int, ...]]:
    """Build phase estimation for one of two fixed textbook examples."""
    if number not in SHOR_CASES:
        raise ValueError("Choose the fixed textbook example 15 or 21.")
    base = SHOR_CASES[number]
    work_size = number.bit_length()
    phase = tuple(range(PHASE_BITS))
    work = list(range(PHASE_BITS, PHASE_BITS + work_size))
    circuit = QuantumCircuit(PHASE_BITS + work_size)
    circuit.x(work[0])
    circuit.h(phase)
    dimension = 2**work_size
    for index, control in enumerate(phase):
        multiplier = pow(base, 2**index, number)
        if multiplier == 1:
            continue
        # Place the phase control above the work register in the gate's bit order.
        # Aer can apply this block-diagonal unitary directly.
        matrix = np.zeros((2 * dimension, 2 * dimension))
        matrix[:dimension, :dimension] = np.eye(dimension)
        for value in range(dimension):
            destination = multiplier * value % number if value < number else value
            matrix[dimension + destination, dimension + value] = 1
        operation = UnitaryGate(matrix, label=f"Ctrl ×{multiplier} mod {number}")
        circuit.append(operation, [*work, control])
    circuit.append(QFTGate(PHASE_BITS).inverse(), phase)
    return circuit, phase


@dataclass(frozen=True)
class PhaseResult:
    bits: str
    shots: int
    fraction: str
    order: int | None
    factors: tuple[int, int] | None


def interpret_shor(number: int, counts: dict[str, int]) -> list[PhaseResult]:
    """Classically interpret only the fixed examples' sampled phase peaks."""
    base = SHOR_CASES[number]
    results = []
    for bits, shots in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        phase = Fraction(int(bits, 2), 2**PHASE_BITS).limit_denominator(number - 1)
        order = phase.denominator
        valid = phase.numerator != 0 and pow(base, order, number) == 1
        if valid:
            valid = all(
                pow(base, divisor, number) != 1
                for divisor in range(1, order)
                if order % divisor == 0
            )
        factors = None
        if valid and order % 2 == 0:
            half = pow(base, order // 2, number)
            candidate = gcd(half - 1, number)
            if half not in {1, number - 1} and 1 < candidate < number:
                other = number // candidate
                factors = (min(candidate, other), max(candidate, other))
        results.append(PhaseResult(bits, shots, str(phase), order if valid else None, factors))
    return results


def ry_from_degrees(degrees: int) -> float:
    return degrees * pi / 180
