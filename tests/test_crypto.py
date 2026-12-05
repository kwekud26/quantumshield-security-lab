import pytest

from quantumshield.crypto_lab import run_benchmark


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
