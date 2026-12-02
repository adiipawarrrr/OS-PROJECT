# Memory Allocation Simulator

An interactive Python application for demonstrating the **First Fit, Best Fit and Worst Fit** memory-allocation strategies. It provides a step-by-step allocation trace, a visual memory map, fragmentation analysis, performance indicators, CSV export and automated tests.

## 1. Project at a glance

| Item | Details |
|---|---|
| Project | Memory Allocation Simulator |
| Course area | Operating Systems — Memory Management |
| Language | Python 3.10 or later |
| Interface | Streamlit web application |
| Visuals | Plotly charts |
| Data handling | Pandas |
| Algorithms | First Fit, Best Fit, Worst Fit |
| Allocation models | Dynamic partitioning and fixed partitioning |

## 2. Features

- Runs First Fit, Best Fit and Worst Fit on the same input for direct comparison.
- Accepts comma-, space- or newline-separated positive integer sizes.
- Displays process-by-process allocation decisions, block selection, start address and residual capacity.
- Identifies processes that cannot be allocated and explains the reason.
- Visualizes allocated memory, free holes and internal waste on a single address-space map.
- Calculates memory utilization, remaining memory, internal fragmentation, external fragmentation, allocation success rate, largest free hole and free-hole count.
- Measures candidate inspections and local execution time as performance indicators.
- Exports all algorithm traces to CSV.
- Includes 15 automated unit tests for normal, boundary, fragmentation and invalid-input cases.

## 3. Allocation models and definitions

The simulator offers two models so the fragmentation calculations remain conceptually correct.

### Dynamic partitioning (default)
A selected free hole is split into a process allocation and a residual free hole. The process consumes exactly its requested size, so internal fragmentation is zero in this idealized model. External fragmentation is summarized as:

`External fragmentation (%) = (1 - largest free hole / total free memory) × 100`

A process failure is specifically classified as an external-fragmentation case when total free memory is at least as large as the request, but the largest individual free hole is smaller than the request.

### Fixed partitioning
The entire selected memory partition is reserved for one process. Unused capacity inside that allocated partition is internal fragmentation:

`Internal fragmentation = selected partition size - process size`

In fixed-partition mode, the classic external-fragmentation percentage is not reported; unused unallocated partitions are shown as free memory.

## 4. Installation

1. Install Python 3.10 or later.
2. Extract this project folder.
3. Open a terminal in the project folder.
4. Create and activate a virtual environment (recommended).

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 5. Run the application

```bash
streamlit run app.py
```

Streamlit prints a local address (normally `http://localhost:8501`). Open that address in a browser.

The reference input from the capstone brief is pre-filled:

- Memory blocks: `100, 500, 200, 300, 600`
- Process sizes: `212, 417, 112, 426`

Change the inputs or allocation model in the sidebar and select **Run simulation**.

## 6. Run tests

```bash
python -m pytest -q
```

The tests cover reference examples, fit selection, fixed-partition internal fragmentation, dynamic external fragmentation, exact-fit allocation, insufficient memory, invalid/empty input, parser behaviour and memory-accounting invariants.

## 7. Project structure

```text
Memory_Allocation_Simulator/
├── app.py                         # Streamlit interface and visualizations
├── memory_simulator.py             # Independent allocation engine
├── requirements.txt                # Python dependencies
├── README.md                       # Setup and user guide
├── tests/
│   └── test_memory_simulator.py     # Automated unit and boundary tests
├── sample_data/
│   ├── reference_scenario.txt       # Input values from the capstone brief
│   ├── reference_summary.csv        # Results for both allocation models
│   └── reference_dynamic_trace.csv  # Per-process algorithm trace
├── docs/
│   ├── Project_Report.docx           # Formal capstone report
│   ├── Project_Report.pdf            # PDF copy of report
│   ├── Test_Plan.md                  # Test-case matrix and verified run
│   ├── Viva_Questions.md             # Viva preparation
│   └── evidence/                     # Memory maps, charts, trace and test evidence
├── run_app.sh                       # macOS/Linux launch helper
├── run_app.bat                      # Windows launch helper
└── .gitignore
```

## 8. GitHub submission

This folder is structured to be committed as a Git repository. To publish it, create a new empty repository on GitHub and run the following commands from this folder (replace the URL with the repository URL you create):

```bash
git init
git add .
git commit -m "Build memory allocation simulator capstone"
git branch -M main
git remote add origin https://github.com/<your-account>/<your-repository>.git
git push -u origin main
```

Do not put passwords, API keys or private information in the repository. The project has no API keys or external service credentials.

## 9. Suggested three-member work split

| Role | Primary responsibility | Evidence to prepare |
|---|---|---|
| Member 1 — Core logic | Fit algorithms, allocation engine, accounting rules | Algorithm explanation, code walkthrough, unit tests |
| Member 2 — Interface and visualization | Streamlit UI, memory map, charts, CSV export | UI walkthrough, screenshots, interaction demo |
| Member 3 — Testing and documentation | Test plan, test execution, report, README, GitHub setup | Test evidence, report, limitations, viva coordination |

All members should understand the full code and be able to explain every algorithm during the individual viva.

## 10. Important scope note

The application is a deterministic educational simulator. It does not allocate or reserve actual RAM in the host operating system. Wall-clock execution times are environment-dependent; candidate inspections provide a more stable indicator of algorithmic search effort for the same workload.
