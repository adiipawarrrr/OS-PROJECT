# Viva Preparation — Memory Allocation Simulator

## Core concepts

**1. What problem does this project solve?**

It demonstrates how operating systems can choose a free memory region for a process and how different allocation strategies affect allocation success, remaining memory and fragmentation.

**2. What is First Fit?**

It scans free holes in address order and chooses the first hole large enough for the requested process. It can stop at the first valid match.

**3. What is Best Fit?**

It selects the smallest available hole that is still large enough for the process. It must inspect all current holes in this implementation to identify the smallest suitable one.

**4. What is Worst Fit?**

It selects the largest available hole that can hold the process. It must inspect all current holes to identify the largest suitable one.

**5. What is internal fragmentation?**

It is unused capacity inside a partition that has already been allocated. In the fixed-partition model, it is the selected partition size minus the process size.

**6. What is external fragmentation?**

It occurs when free memory is split into separate holes so that the total free capacity may be sufficient, but no single contiguous hole can satisfy a request. This is explicitly demonstrated in dynamic partitioning.

**7. Why is internal fragmentation zero for dynamic partitioning in this simulator?**

Because the dynamic model splits a selected free hole and assigns exactly the requested number of units to the process. The residual capacity remains available as a separate free hole. This is an idealized variable-partition model.

**8. Why can Best Fit allocate more processes than First Fit in one example but not always?**

The result depends on the sizes and order of the requests. Best Fit may preserve a large hole for a later large process, but it can also create many small holes. There is no strategy that wins for every workload.

**9. What is the difference between fixed and dynamic partitioning here?**

Fixed partitioning reserves a whole original block per process, potentially wasting capacity inside it. Dynamic partitioning splits holes and returns unused capacity to the free-hole list.

**10. What does the external fragmentation percentage represent?**

It is calculated as `1 - (largest free hole / total free memory)`, multiplied by 100. It summarizes how dispersed the remaining free memory is; it is not a universal operating-system standard metric.

## Implementation and testing

**11. How does the simulator choose a hole?**

The `_select_hole` function implements each strategy. First Fit stops at the first suitable hole; Best Fit and Worst Fit inspect the full free-hole list.

**12. How are process IDs assigned?**

The simulator labels processes in input order as P1, P2, P3 and so on.

**13. What happens when no hole is large enough?**

The process is marked Not allocated. In dynamic mode, the simulator checks whether total free memory is sufficient but the largest hole is too small; if so, it reports external fragmentation.

**14. What is the memory-accounting invariant?**

Allocated process memory + internal fragmentation + remaining free memory = total memory. The engine checks this condition before returning a result.

**15. How is performance compared?**

The project reports candidate-hole inspections as a stable indicator of search effort and elapsed time as a local timing observation. Runtime varies with hardware, Python version and system load.

**16. Does this program allocate real RAM?**

No. It models an allocation strategy in Python and visualizes a simulated address space. It does not make operating-system memory allocation system calls.

**17. What is one limitation?**

The simulator processes requests sequentially and does not compact memory, move processes, model concurrent requests or implement paging/address translation.

**18. What can be added in the future?**

Next Fit, compaction, deallocation, process completion times, animated allocation steps, fragmentation over time and exportable benchmark reports.

## Live demonstration sequence

1. Open the app with the brief's sample input.
2. Run the default Dynamic Partitioning model and compare all three algorithms.
3. Select each algorithm in the detailed trace control and inspect the memory map and process decisions.
4. Switch to Fixed Partitioning and explain internal fragmentation.
5. Enter the external-fragmentation test `[100, 500]` with processes `[450, 120]` and explain why the second process cannot fit despite 150 units remaining.
6. Run the automated test suite and show that the accounting invariant is tested.

## Live code-modification exercise

The capstone brief expects a live modification during the viva. A safe demonstration is to change the deterministic tie-break rule in Best Fit while keeping the Best Fit selection criterion unchanged.

1. Open `memory_simulator.py` and locate `_select_hole`.
2. Find the Best Fit selection line:

   ```python
   selected = min(eligible, key=lambda item: (item[1].size, item[1].start))
   ```
3. Temporarily change the tie-breaker to prefer the highest starting address when two holes have the same size:

   ```python
   selected = min(eligible, key=lambda item: (item[1].size, -item[1].start))
   ```
4. Run Best Fit in Dynamic Partitioning mode with memory blocks `[300, 300]` and process sizes `[200, 200, 50]`.
5. With the original rule, P3 uses the lower-address 100-unit hole (start address 200). With the modified tie-breaker, P3 uses the higher-address 100-unit hole (start address 500). Both are Best Fit because the selected holes have equal sizes; only the tie policy changed.
6. Restore the original line after the demonstration and run `python -m pytest -q` again.

This demonstrates a controlled live source-code modification without changing the three allocation strategies or the memory-accounting rules.
