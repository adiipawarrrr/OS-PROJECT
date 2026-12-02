"""Core allocation engine for the Memory Allocation Simulator capstone.

Supports First Fit, Best Fit and Worst Fit in two explicitly distinguished
allocation models:
  * Dynamic partitioning: split a selected free hole; internal fragmentation
    is zero and external fragmentation is measured from the remaining holes.
  * Fixed partitioning: assign an entire partition to one process; unused
    capacity inside an allocated partition is internal fragmentation.

The functions in this module do not depend on Streamlit or Plotly and can be
used independently in tests or other Python applications.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from time import perf_counter
from typing import Iterable, Literal, Sequence

Algorithm = Literal["First Fit", "Best Fit", "Worst Fit"]
AllocationMode = Literal["Dynamic Partitioning", "Fixed Partitioning"]

ALGORITHMS: tuple[Algorithm, ...] = ("First Fit", "Best Fit", "Worst Fit")
ALLOCATION_MODES: tuple[AllocationMode, ...] = (
    "Dynamic Partitioning",
    "Fixed Partitioning",
)


class InputValidationError(ValueError):
    """Raised when memory or process input is invalid."""


@dataclass(frozen=True)
class Hole:
    start: int
    size: int
    source_block: int


@dataclass(frozen=True)
class AllocationRecord:
    process_id: str
    process_size: int
    status: str
    allocated_block: int | None
    allocated_address: int | None
    selected_hole_size: int | None
    remaining_in_hole: int | None
    internal_fragmentation: int
    reason: str = ""


@dataclass(frozen=True)
class MemorySegment:
    start: int
    size: int
    kind: str  # process, free, internal
    label: str
    source_block: int
    process_id: str | None = None


@dataclass
class SimulationResult:
    algorithm: Algorithm
    mode: AllocationMode
    initial_blocks: list[int]
    process_sizes: list[int]
    total_memory: int
    allocated_process_memory: int
    remaining_memory: int
    internal_fragmentation: int
    largest_free_hole: int
    free_hole_count: int
    external_fragmentation_pct: float
    memory_utilization_pct: float
    allocation_successes: int
    allocation_failures: int
    allocation_success_rate_pct: float
    external_fragmented_failures: int
    candidate_scans: int
    elapsed_seconds: float
    trace: list[AllocationRecord]
    memory_map: list[MemorySegment]
    remaining_holes: list[Hole]

    def to_dict(self) -> dict:
        """Return a JSON-friendly representation of the simulation."""
        return {
            "algorithm": self.algorithm,
            "mode": self.mode,
            "initial_blocks": self.initial_blocks,
            "process_sizes": self.process_sizes,
            "total_memory": self.total_memory,
            "allocated_process_memory": self.allocated_process_memory,
            "remaining_memory": self.remaining_memory,
            "internal_fragmentation": self.internal_fragmentation,
            "largest_free_hole": self.largest_free_hole,
            "free_hole_count": self.free_hole_count,
            "external_fragmentation_pct": self.external_fragmentation_pct,
            "memory_utilization_pct": self.memory_utilization_pct,
            "allocation_successes": self.allocation_successes,
            "allocation_failures": self.allocation_failures,
            "allocation_success_rate_pct": self.allocation_success_rate_pct,
            "external_fragmented_failures": self.external_fragmented_failures,
            "candidate_scans": self.candidate_scans,
            "elapsed_seconds": self.elapsed_seconds,
            "trace": [asdict(item) for item in self.trace],
            "memory_map": [asdict(item) for item in self.memory_map],
            "remaining_holes": [asdict(item) for item in self.remaining_holes],
        }


def validate_inputs(
    memory_blocks: Sequence[int],
    process_sizes: Sequence[int],
    algorithm: str | None = None,
    mode: str | None = None,
) -> None:
    """Validate all user-controlled simulator inputs."""
    if not isinstance(memory_blocks, Sequence) or isinstance(memory_blocks, (str, bytes)):
        raise InputValidationError("Memory blocks must be a sequence of positive integers.")
    if not isinstance(process_sizes, Sequence) or isinstance(process_sizes, (str, bytes)):
        raise InputValidationError("Process sizes must be a sequence of positive integers.")
    if not memory_blocks:
        raise InputValidationError("Enter at least one memory block.")
    if not process_sizes:
        raise InputValidationError("Enter at least one process.")

    for label, values in (("Memory block", memory_blocks), ("Process size", process_sizes)):
        for index, value in enumerate(values, start=1):
            if isinstance(value, bool) or not isinstance(value, int):
                raise InputValidationError(f"{label} {index} must be a whole number.")
            if value <= 0:
                raise InputValidationError(f"{label} {index} must be greater than zero.")

    if algorithm is not None and algorithm not in ALGORITHMS:
        raise InputValidationError(f"Algorithm must be one of: {', '.join(ALGORITHMS)}.")
    if mode is not None and mode not in ALLOCATION_MODES:
        raise InputValidationError(
            f"Allocation mode must be one of: {', '.join(ALLOCATION_MODES)}."
        )


def parse_integer_list(raw: str, field_name: str) -> list[int]:
    """Parse comma-, space- or newline-separated positive integer values."""
    if not isinstance(raw, str) or not raw.strip():
        raise InputValidationError(f"{field_name} cannot be empty.")
    normalized = raw.replace("\n", ",").replace(";", ",")
    tokens: list[str] = []
    for chunk in normalized.split(","):
        tokens.extend(part for part in chunk.split() if part)
    if not tokens:
        raise InputValidationError(f"{field_name} cannot be empty.")

    values: list[int] = []
    for index, token in enumerate(tokens, start=1):
        try:
            # Reject decimals and scientific notation instead of silently truncating.
            if token.startswith("+"):
                token = token[1:]
            if not token.isdigit():
                raise ValueError
            value = int(token)
        except ValueError as exc:
            raise InputValidationError(
                f"{field_name}: value {index} ('{token}') is not a valid positive integer."
            ) from exc
        if value <= 0:
            raise InputValidationError(f"{field_name}: value {index} must be greater than zero.")
        values.append(value)
    return values


def _select_hole(holes: list[Hole], process_size: int, algorithm: Algorithm) -> tuple[int | None, int]:
    """Return selected hole index and number of candidates inspected."""
    if algorithm == "First Fit":
        for index, hole in enumerate(holes):
            if hole.size >= process_size:
                return index, index + 1
        return None, len(holes)

    # Best Fit and Worst Fit must examine every available hole.
    eligible = [(index, hole) for index, hole in enumerate(holes) if hole.size >= process_size]
    scans = len(holes)
    if not eligible:
        return None, scans
    if algorithm == "Best Fit":
        selected = min(eligible, key=lambda item: (item[1].size, item[1].start))
    else:
        # On equal-sized largest holes, select the earliest address deterministically.
        selected = min(eligible, key=lambda item: (-item[1].size, item[1].start))
    return selected[0], scans


def simulate(
    memory_blocks: Sequence[int],
    process_sizes: Sequence[int],
    algorithm: Algorithm,
    mode: AllocationMode = "Dynamic Partitioning",
) -> SimulationResult:
    """Run one allocation algorithm and return its complete trace and metrics."""
    validate_inputs(memory_blocks, process_sizes, algorithm, mode)
    blocks = list(memory_blocks)
    processes = list(process_sizes)
    total_memory = sum(blocks)

    # Blocks are laid out contiguously in one address space.
    initial_holes: list[Hole] = []
    address = 0
    for block_index, block_size in enumerate(blocks, start=1):
        initial_holes.append(Hole(address, block_size, block_index))
        address += block_size

    holes = list(initial_holes)
    trace: list[AllocationRecord] = []
    segments: list[MemorySegment] = []
    allocated_process_memory = 0
    internal_fragmentation = 0
    candidate_scans = 0
    external_fragmented_failures = 0

    started = perf_counter()
    for process_index, process_size in enumerate(processes, start=1):
        process_id = f"P{process_index}"
        selected_index, scans = _select_hole(holes, process_size, algorithm)
        candidate_scans += scans

        if selected_index is None:
            total_free_now = sum(hole.size for hole in holes)
            largest_now = max((hole.size for hole in holes), default=0)
            is_external = (
                mode == "Dynamic Partitioning"
                and total_free_now >= process_size
                and largest_now < process_size
            )
            if is_external:
                reason = "External fragmentation: total free memory is sufficient, but no single free hole is large enough."
                external_fragmented_failures += 1
            elif mode == "Fixed Partitioning":
                reason = "No currently free partition is large enough for this process."
            else:
                reason = "Insufficient total free memory for this process."

            trace.append(
                AllocationRecord(
                    process_id=process_id,
                    process_size=process_size,
                    status="Not allocated",
                    allocated_block=None,
                    allocated_address=None,
                    selected_hole_size=None,
                    remaining_in_hole=None,
                    internal_fragmentation=0,
                    reason=reason,
                )
            )
            continue

        selected_hole = holes.pop(selected_index)
        allocated_process_memory += process_size
        if mode == "Dynamic Partitioning":
            leftover = selected_hole.size - process_size
            segments.append(
                MemorySegment(
                    selected_hole.start,
                    process_size,
                    "process",
                    f"{process_id} ({process_size})",
                    selected_hole.source_block,
                    process_id,
                )
            )
            if leftover > 0:
                residual_hole = Hole(
                    selected_hole.start + process_size,
                    leftover,
                    selected_hole.source_block,
                )
                holes.append(residual_hole)
                holes.sort(key=lambda item: item.start)
            trace.append(
                AllocationRecord(
                    process_id,
                    process_size,
                    "Allocated",
                    selected_hole.source_block,
                    selected_hole.start,
                    selected_hole.size,
                    leftover,
                    0,
                    "Allocated from a split-able free hole.",
                )
            )
        else:
            # Fixed partitioning reserves the entire chosen partition.
            waste = selected_hole.size - process_size
            internal_fragmentation += waste
            segments.append(
                MemorySegment(
                    selected_hole.start,
                    process_size,
                    "process",
                    f"{process_id} ({process_size})",
                    selected_hole.source_block,
                    process_id,
                )
            )
            if waste > 0:
                segments.append(
                    MemorySegment(
                        selected_hole.start + process_size,
                        waste,
                        "internal",
                        f"Internal waste ({waste})",
                        selected_hole.source_block,
                    )
                )
            trace.append(
                AllocationRecord(
                    process_id,
                    process_size,
                    "Allocated",
                    selected_hole.source_block,
                    selected_hole.start,
                    selected_hole.size,
                    0,
                    waste,
                    "The entire fixed partition is reserved for this process.",
                )
            )

    elapsed_seconds = perf_counter() - started
    holes.sort(key=lambda item: item.start)
    segments.extend(
        MemorySegment(
            hole.start,
            hole.size,
            "free",
            f"Free ({hole.size})",
            hole.source_block,
        )
        for hole in holes
    )
    segments.sort(key=lambda item: item.start)

    remaining_memory = sum(hole.size for hole in holes)
    largest_free_hole = max((hole.size for hole in holes), default=0)
    if mode == "Dynamic Partitioning" and remaining_memory > 0:
        external_fragmentation_pct = (1 - largest_free_hole / remaining_memory) * 100
    else:
        external_fragmentation_pct = 0.0

    successes = sum(record.status == "Allocated" for record in trace)
    failures = len(trace) - successes
    success_rate = (successes / len(trace) * 100) if trace else 0.0
    utilization = allocated_process_memory / total_memory * 100 if total_memory else 0.0

    # Validate the accounting identity before returning a result.
    accounted_memory = allocated_process_memory + internal_fragmentation + remaining_memory
    if accounted_memory != total_memory:
        raise RuntimeError(
            f"Memory accounting invariant failed: {accounted_memory} != {total_memory}."
        )

    return SimulationResult(
        algorithm=algorithm,
        mode=mode,
        initial_blocks=blocks,
        process_sizes=processes,
        total_memory=total_memory,
        allocated_process_memory=allocated_process_memory,
        remaining_memory=remaining_memory,
        internal_fragmentation=internal_fragmentation,
        largest_free_hole=largest_free_hole,
        free_hole_count=len(holes),
        external_fragmentation_pct=external_fragmentation_pct,
        memory_utilization_pct=utilization,
        allocation_successes=successes,
        allocation_failures=failures,
        allocation_success_rate_pct=success_rate,
        external_fragmented_failures=external_fragmented_failures,
        candidate_scans=candidate_scans,
        elapsed_seconds=elapsed_seconds,
        trace=trace,
        memory_map=segments,
        remaining_holes=holes,
    )


def compare_algorithms(
    memory_blocks: Sequence[int],
    process_sizes: Sequence[int],
    mode: AllocationMode = "Dynamic Partitioning",
) -> dict[Algorithm, SimulationResult]:
    """Run all three strategies on identical input for a fair comparison."""
    validate_inputs(memory_blocks, process_sizes, mode=mode)
    return {
        algorithm: simulate(memory_blocks, process_sizes, algorithm, mode)
        for algorithm in ALGORITHMS
    }


def sample_scenario() -> tuple[list[int], list[int]]:
    """Reference scenario specified in the supplied capstone instructions."""
    return [100, 500, 200, 300, 600], [212, 417, 112, 426]
