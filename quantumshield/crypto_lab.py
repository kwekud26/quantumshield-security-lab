"""Local microbenchmarks using ephemeral keys and synthetic messages."""

from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from secrets import token_bytes
from time import perf_counter_ns
from typing import TypeVar

import numpy as np
from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, padding, rsa, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pqcrypto import InvalidSignatureError
from pqcrypto.kem import ml_kem_768
from pqcrypto.sign import ml_dsa_65, slh_dsa_sha2_128f

SUITES = ("Classical primitives", "Key establishment", "Digital signatures")
T = TypeVar("T")


@dataclass(frozen=True)
class Timing:
    algorithm: str
    operation: str
    median_us: float
    p95_us: float


@dataclass(frozen=True)
class Artifact:
    algorithm: str
    artifact: str
    bytes: int
    encoding: str


@dataclass
class BenchmarkResult:
    timings: list[Timing]
    artifacts: list[Artifact]
    checks: list[str]


class Benchmark:
    def __init__(self, repeats: int) -> None:
        self.repeats = repeats
        self.result = BenchmarkResult([], [], [])

    def measure(self, algorithm: str, operation: str, call: Callable[[], T]) -> T:
        value = call()
        elapsed = []
        for _ in range(self.repeats):
            start = perf_counter_ns()
            sample = call()
            elapsed.append((perf_counter_ns() - start) / 1000)
            value = sample
        self.result.timings.append(
            Timing(
                algorithm, operation, float(np.median(elapsed)), float(np.percentile(elapsed, 95))
            )
        )
        return value

    def size(self, name: str, description: str, value: bytes, encoding: str = "Raw") -> None:
        self.result.artifacts.append(Artifact(name, description, len(value), encoding))


def _expect_rejection(error: type[Exception], call: Callable[[], object]) -> None:
    try:
        call()
    except error:
        return
    raise RuntimeError("The negative cryptographic control accepted modified input.")


def _classical(benchmark: Benchmark, data: bytes) -> None:
    name = "AES-256-GCM"
    key = benchmark.measure(name, "Generate key", lambda: AESGCM.generate_key(bit_length=256))
    cipher = AESGCM(key)
    context = b"quantumshield-demo"

    def seal() -> tuple[bytes, bytes]:
        nonce = token_bytes(12)
        return nonce, cipher.encrypt(nonce, data, context)

    nonce, ciphertext = benchmark.measure(name, "Encrypt + generate nonce", seal)
    opened = benchmark.measure(
        name, "Authenticated decrypt", lambda: cipher.decrypt(nonce, ciphertext, context)
    )
    if opened != data:
        raise RuntimeError("AES-GCM round trip failed.")
    modified = ciphertext[:-1] + bytes([ciphertext[-1] ^ 1])
    _expect_rejection(InvalidTag, lambda: cipher.decrypt(nonce, modified, context))
    benchmark.size(name, "Nonce", nonce)
    benchmark.size(name, "Ciphertext + authentication tag", ciphertext)
    digest = benchmark.measure("SHA-256", "Digest", lambda: sha256(data).digest())
    benchmark.size("SHA-256", "Digest", digest)
    benchmark.result.checks.append("AES-GCM recovered the payload and rejected a modified tag.")


def _key_establishment(benchmark: Benchmark) -> None:
    name = "X25519"
    alice = benchmark.measure(name, "Generate keypair", x25519.X25519PrivateKey.generate)
    bob = x25519.X25519PrivateKey.generate()
    peer = bob.public_key()
    shared = benchmark.measure(name, "Derive peer secret", lambda: alice.exchange(peer))
    if shared != bob.exchange(alice.public_key()):
        raise RuntimeError("X25519 peers derived different secrets.")
    benchmark.size(name, "Public key", alice.public_key().public_bytes_raw())
    benchmark.result.checks.append("X25519 peers derived matching secrets.")

    name = "ML-KEM-768"
    public, private = benchmark.measure(name, "Generate keypair", ml_kem_768.keygen)
    ciphertext, secret = benchmark.measure(name, "Encapsulate", lambda: ml_kem_768.encaps(public))
    recovered = benchmark.measure(
        name, "Decapsulate", lambda: ml_kem_768.decaps(private, ciphertext)
    )
    if recovered != secret:
        raise RuntimeError("ML-KEM peers derived different secrets.")
    modified = ciphertext[:-1] + bytes([ciphertext[-1] ^ 1])
    if ml_kem_768.decaps(private, modified) == secret:
        raise RuntimeError("ML-KEM decapsulated a modified ciphertext to the original secret.")
    benchmark.size(name, "Public key", public)
    benchmark.size(name, "Encapsulation ciphertext", ciphertext)
    benchmark.result.checks.append(
        "ML-KEM matched both secrets and returned a different secret for modified ciphertext."
    )


def _classical_signatures(benchmark: Benchmark, data: bytes) -> None:
    name = "RSA-2048-PSS"
    private = benchmark.measure(
        name, "Generate keypair", lambda: rsa.generate_private_key(65537, 2048)
    )
    public = private.public_key()
    pss = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH)
    signature = benchmark.measure(name, "Sign", lambda: private.sign(data, pss, hashes.SHA256()))
    benchmark.measure(name, "Verify", lambda: public.verify(signature, data, pss, hashes.SHA256()))
    _expect_rejection(
        InvalidSignature, lambda: public.verify(signature, data + b"!", pss, hashes.SHA256())
    )
    der = public.public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    benchmark.size(name, "Public key", der, "DER SPKI")
    benchmark.size(name, "Signature", signature)

    name = "Ed25519"
    ed_private = benchmark.measure(name, "Generate keypair", ed25519.Ed25519PrivateKey.generate)
    ed_public = ed_private.public_key()
    ed_signature = benchmark.measure(name, "Sign", lambda: ed_private.sign(data))
    benchmark.measure(name, "Verify", lambda: ed_public.verify(ed_signature, data))
    _expect_rejection(InvalidSignature, lambda: ed_public.verify(ed_signature, data + b"!"))
    benchmark.size(name, "Public key", ed_public.public_bytes_raw())
    benchmark.size(name, "Signature", ed_signature)
    benchmark.result.checks.append("RSA-PSS and Ed25519 rejected a modified message.")


def _pq_signatures(benchmark: Benchmark, data: bytes) -> None:
    for name, implementation in (
        ("ML-DSA-65", ml_dsa_65),
        ("SLH-DSA-SHA2-128f", slh_dsa_sha2_128f),
    ):
        public, private = benchmark.measure(name, "Generate keypair", implementation.keygen)
        signature = benchmark.measure(name, "Sign", lambda: implementation.sign(private, data))  # noqa: B023
        benchmark.measure(
            name,
            "Verify",
            lambda: implementation.verify(public, data, signature),  # noqa: B023
        )
        _expect_rejection(
            InvalidSignatureError,
            lambda: implementation.verify(public, data + b"!", signature),  # noqa: B023
        )
        benchmark.size(name, "Public key", public)
        benchmark.size(name, "Signature", signature)
        benchmark.result.checks.append(f"{name} rejected a modified message.")


def run_benchmark(suite: str, repeats: int, payload_bytes: int) -> BenchmarkResult:
    if suite not in SUITES or not 3 <= repeats <= 30 or not 1 <= payload_bytes <= 65536:
        raise ValueError("Choose a supported suite, 3–30 samples, and 1–65,536 payload bytes.")
    benchmark = Benchmark(repeats)
    data = b"Q" * payload_bytes
    if suite == "Classical primitives":
        _classical(benchmark, data)
    elif suite == "Key establishment":
        _key_establishment(benchmark)
    else:
        _classical_signatures(benchmark, data)
        _pq_signatures(benchmark, data)
    return benchmark.result
