"""Server-side resource policy for the anonymous demonstration."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from os import environ
from pathlib import Path
from threading import BoundedSemaphore

PUBLIC_MODE_ENV = "QUANTUMSHIELD_PUBLIC_DEMO"
BENCHMARK_COOLDOWN_SECONDS = 5
_PUBLIC_COMPUTE = BoundedSemaphore(1)
_COMMUNITY_CLOUD_CHECKOUT = Path("/mount/src")


@dataclass(frozen=True)
class WorkloadLimits:
    shots: int
    grover_qubits: int
    grover_iterations: int
    benchmark_samples: int
    benchmark_payload: int


LOCAL_LIMITS = WorkloadLimits(4096, 5, 8, 30, 65536)
PUBLIC_LIMITS = WorkloadLimits(1024, 4, 5, 8, 16384)


def public_mode() -> bool:
    # Community Cloud checks out repos here, including deployments using app.py.
    return environ.get(PUBLIC_MODE_ENV) == "1" or Path(__file__).resolve().is_relative_to(
        _COMMUNITY_CLOUD_CHECKOUT
    )


def workload_limits() -> WorkloadLimits:
    return PUBLIC_LIMITS if public_mode() else LOCAL_LIMITS


class DemoCapacityError(RuntimeError):
    """The shared public demo compute slot is already in use."""


@contextmanager
def compute_slot() -> Iterator[None]:
    if not public_mode():
        yield
        return
    if not _PUBLIC_COMPUTE.acquire(blocking=False):
        raise DemoCapacityError("The public lab is busy. Try again after the current run finishes.")
    try:
        yield
    finally:
        _PUBLIC_COMPUTE.release()
