import pytest

from quantumshield.crypto_lab import HYBRID, _hybrid_key, run_benchmark


@pytest.mark.parametrize(
    "suite,algorithm,artifact, size",
    [
        ("Classical primitives", "AES-256-GCM", "Ciphertext + authentication tag", 144),
        ("Key establishment", "ML-KEM-768", "Encapsulation ciphertext", 1088),
        ("Digital signatures", "ML-DSA-65", "Signature", 3309),
        ("Digital signatures", "SLH-DSA-SHA2-128f", "Signature", 17088),
    ],
)
def test_benchmark_round_trips_controls_and_sizes(suite, algorithm, artifact, size):
    report = run_benchmark(suite, repeats=3, payload_bytes=128)
    assert report.checks
    assert any(
        (row.algorithm, row.artifact, row.bytes) == (algorithm, artifact, size)
        for row in report.artifacts
    )
    assert all(0 < timing.median_us <= timing.p95_us for timing in report.timings)


def test_rejects_expensive_benchmark_inputs():
    with pytest.raises(ValueError, match="30 samples"):
        run_benchmark("Digital signatures", repeats=31, payload_bytes=128)


def test_hybrid_public_artifacts_and_positive_and_negative_confirmation():
    result = run_benchmark("Key establishment", repeats=3, payload_bytes=128)
    sizes = {row.artifact: row.bytes for row in result.artifacts if row.algorithm == HYBRID}
    assert sizes == {"Initiator offer": 1216, "Responder offer": 1120}
    assert any("rejected changes to either public component" in item for item in result.checks)


def test_hybrid_key_derivation_binds_both_inputs_and_transcript():
    pq, classical = b"P" * 32, b"C" * 32
    baseline = _hybrid_key(pq, classical, b"first")
    assert len(baseline) == 32
    assert baseline != _hybrid_key(classical, pq, b"first")
    assert baseline != _hybrid_key(pq, classical, b"second")
