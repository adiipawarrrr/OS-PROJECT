import pytest

from memory_simulator import (
    InputValidationError,
    compare_algorithms,
    parse_integer_list,
    simulate,
)


SAMPLE_BLOCKS = [100, 500, 200, 300, 600]
SAMPLE_PROCESSES = [212, 417, 112, 426]


def test_reference_scenario_first_fit_dynamic():
    result = simulate(SAMPLE_BLOCKS, SAMPLE_PROCESSES, "First Fit")
    assert [r.allocated_block for r in result.trace[:3]] == [2, 5, 2]
    assert result.trace[-1].status == "Not allocated"
    assert result.trace[-1].reason.startswith("Insufficient total free memory") is False
    assert result.allocation_successes == 3
    assert result.allocated_process_memory == 741
    assert result.remaining_memory == 959
    assert result.internal_fragmentation == 0
    assert result.largest_free_hole == 300


def test_reference_scenario_best_fit_dynamic():
    result = simulate(SAMPLE_BLOCKS, SAMPLE_PROCESSES, "Best Fit")
    assert [r.allocated_block for r in result.trace] == [4, 2, 3, 5]
    assert result.allocation_successes == 4
    assert result.allocated_process_memory == 1167
    assert result.remaining_memory == 533
    assert result.largest_free_hole == 174


def test_reference_scenario_worst_fit_dynamic():
    result = simulate(SAMPLE_BLOCKS, SAMPLE_PROCESSES, "Worst Fit")
    assert [r.allocated_block for r in result.trace[:3]] == [5, 2, 5]
    assert result.trace[-1].status == "Not allocated"
    assert result.allocation_successes == 3
    assert result.remaining_memory == 959


def test_fixed_partitioning_calculates_internal_fragmentation():
    result = simulate([100, 200], [70, 150], "First Fit", "Fixed Partitioning")
    assert result.internal_fragmentation == 80
    assert result.remaining_memory == 0
    assert result.external_fragmentation_pct == 0
    assert result.allocated_process_memory + result.internal_fragmentation == 300


def test_dynamic_partitioning_can_report_external_fragmentation():
    result = simulate([100, 500], [450, 120], "First Fit", "Dynamic Partitioning")
    assert result.trace[1].status == "Not allocated"
    assert result.external_fragmented_failures == 1
    assert result.remaining_memory == 150
    assert result.largest_free_hole == 100
    assert result.external_fragmentation_pct == pytest.approx(33.333333, rel=1e-5)


def test_exact_fit_leaves_no_internal_or_residual_fragment():
    result = simulate([256], [256], "Best Fit")
    assert result.trace[0].status == "Allocated"
    assert result.remaining_memory == 0
    assert result.internal_fragmentation == 0
    assert result.free_hole_count == 0


def test_process_larger_than_total_memory_is_not_allocated():
    result = simulate([100, 200], [301], "Worst Fit")
    assert result.allocation_failures == 1
    assert result.trace[0].status == "Not allocated"
    assert result.remaining_memory == 300


def test_invalid_zero_or_negative_values_are_rejected():
    with pytest.raises(InputValidationError):
        simulate([100, 0], [20], "First Fit")
    with pytest.raises(InputValidationError):
        simulate([100], [-5], "First Fit")


def test_empty_inputs_are_rejected():
    with pytest.raises(InputValidationError):
        simulate([], [20], "First Fit")
    with pytest.raises(InputValidationError):
        simulate([100], [], "First Fit")


def test_invalid_algorithm_is_rejected():
    with pytest.raises(InputValidationError):
        simulate([100], [20], "Next Fit")


def test_parser_accepts_commas_spaces_and_newlines():
    assert parse_integer_list("100, 200\n300", "Memory blocks") == [100, 200, 300]
    assert parse_integer_list("10 20;30", "Processes") == [10, 20, 30]


def test_parser_rejects_decimal_and_text_values():
    with pytest.raises(InputValidationError):
        parse_integer_list("10, 20.5", "Memory blocks")
    with pytest.raises(InputValidationError):
        parse_integer_list("10, abc", "Processes")


def test_comparison_runs_all_three_algorithms():
    results = compare_algorithms(SAMPLE_BLOCKS, SAMPLE_PROCESSES)
    assert set(results) == {"First Fit", "Best Fit", "Worst Fit"}
    assert results["Best Fit"].allocation_successes == 4


def test_memory_accounting_invariant_for_many_scenarios():
    scenarios = [
        ([10, 20, 30], [5, 8, 18, 40]),
        ([128, 256, 512], [64, 120, 240, 600]),
        ([1, 1, 1], [1, 1, 1]),
    ]
    for blocks, processes in scenarios:
        for mode in ("Dynamic Partitioning", "Fixed Partitioning"):
            for algorithm in ("First Fit", "Best Fit", "Worst Fit"):
                result = simulate(blocks, processes, algorithm, mode)
                assert (
                    result.allocated_process_memory
                    + result.internal_fragmentation
                    + result.remaining_memory
                    == result.total_memory
                )


def test_memory_map_contains_only_final_non_overlapping_segments():
    result = simulate(SAMPLE_BLOCKS, SAMPLE_PROCESSES, "First Fit")
    assert sum(segment.size for segment in result.memory_map) == result.total_memory
    ordered = sorted(result.memory_map, key=lambda segment: segment.start)
    assert ordered[0].start == 0
    for left, right in zip(ordered, ordered[1:]):
        assert left.start + left.size == right.start
