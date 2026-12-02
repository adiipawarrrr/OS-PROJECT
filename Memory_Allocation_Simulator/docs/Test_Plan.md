# Test Plan and Verified Test Scenarios

The automated tests are implemented in `tests/test_memory_simulator.py`. Run them with `python -m pytest -q` from the project root.

| ID | Category | Input / condition | Expected result |
|---|---|---|---|
| T01 | Normal | Brief sample: blocks 100,500,200,300,600; processes 212,417,112,426 | All three algorithms execute and return complete allocation traces. |
| T02 | Normal | First Fit, dynamic partitioning | P1, P2 and P3 allocate; P4 does not fit; 741 units allocated and 959 remain. |
| T03 | Normal | Best Fit, dynamic partitioning | All four sample processes allocate; 1,167 units allocated and 533 remain. |
| T04 | Normal | Worst Fit, dynamic partitioning | First three sample processes allocate; P4 does not fit; 959 units remain. |
| T05 | Fragmentation | Fixed blocks 100,200; processes 70,150; First Fit | Internal fragmentation is 30 + 50 = 80 units; no free partition remains. |
| T06 | Fragmentation | Dynamic blocks 100,500; processes 450,120; First Fit | P2 fails due to external fragmentation: 150 free units exist, but the largest hole is 100. |
| T07 | Boundary | One 256-unit block and one 256-unit process | Exact fit succeeds; no residual free hole or internal waste. |
| T08 | Boundary | Blocks total 300; process requests 301 | Allocation fails and the original 300 units remain free. |
| T09 | Invalid | Zero or negative memory/process size | `InputValidationError` is raised. |
| T10 | Invalid | Empty block list or empty process list | `InputValidationError` is raised. |
| T11 | Invalid | Unsupported algorithm name | `InputValidationError` is raised. |
| T12 | Parser | Values separated by commas, spaces and newlines | Values are parsed as integers in the original order. |
| T13 | Parser | Decimal or alphabetic input token | Input is rejected with a useful error message. |
| T14 | Invariant | Multiple scenarios, both allocation models, all algorithms | Allocated process memory + internal fragmentation + free memory equals total memory. |

## Test execution record

A completed test run should be captured before submission. Record the date, Python version, command, total passed/failed count and a terminal screenshot in this section or in the final submission package. The source includes the automated test suite; the exact result depends on the environment where it is run.

## Verified package-preparation run

- Command: `python -m pytest -q`
- Result: **15 passed, 0 failed**
- Python syntax check: `app.py`, `memory_simulator.py` and the test module compiled successfully with `python -m py_compile`.
- Additional visual check: final memory-map segments were verified to be contiguous, non-overlapping and equal to total memory.
