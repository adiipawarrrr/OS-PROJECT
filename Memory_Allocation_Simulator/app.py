"""Interactive Streamlit front end for the Memory Allocation Simulator."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from memory_simulator import (
    ALGORITHMS,
    ALLOCATION_MODES,
    InputValidationError,
    compare_algorithms,
    parse_integer_list,
    sample_scenario,
    simulate,
)

st.set_page_config(
    page_title="Memory Allocation Simulator",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Consistent visual system: restrained navy, cyan accent and neutral surfaces.
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
      html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
      .block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1500px; }
      h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.025em; }
      .hero { padding: 1.5rem 1.7rem; border-radius: 18px; background: linear-gradient(120deg,#101d34 0%,#193b5b 62%,#176b78 100%); color: #f8fbff; margin-bottom: 1.15rem; }
      .hero-kicker { color: #a8e5e9; font-size: .76rem; letter-spacing: .14em; font-weight: 700; text-transform: uppercase; }
      .hero-title { font-family: 'Space Grotesk',sans-serif; font-size: 2.15rem; line-height: 1.12; font-weight: 700; margin: .35rem 0 .55rem; }
      .hero-copy { color: #d9e8f3; font-size: .98rem; max-width: 900px; margin: 0; }
      .section-note { color: #637286; font-size: .88rem; margin-top: -.45rem; }
      div[data-testid="stMetric"] { background: #f5f8fb; border: 1px solid #e5edf4; padding: .85rem 1rem; border-radius: 14px; }
      div[data-testid="stMetricLabel"] { color: #64748b; }
      div[data-testid="stMetricValue"] { color: #15263b; font-family: 'Space Grotesk',sans-serif; }
      .small-muted { color: #6b7788; font-size: .82rem; }
      .stTabs [data-baseweb="tab-list"] { gap: .35rem; }
      .stTabs [data-baseweb="tab"] { border-radius: 9px 9px 0 0; padding: .55rem 1rem; }
      div.stButton > button[kind="primary"] { border-radius: 10px; font-weight: 700; }
      [data-testid="stSidebar"] { border-right: 1px solid #e8edf3; }
    </style>
    """,
    unsafe_allow_html=True,
)


def build_memory_figure(result, title: str) -> go.Figure:
    """Render the address space as a horizontal memory map."""
    color_map = {"process": "#1f7891", "free": "#d8e2ec", "internal": "#f1b45b"}
    fig = go.Figure()
    for segment in result.memory_map:
        fig.add_trace(
            go.Bar(
                x=[segment.size],
                y=["Main memory"],
                base=[segment.start],
                orientation="h",
                marker={"color": color_map[segment.kind], "line": {"color": "white", "width": 1.5}},
                name=segment.label,
                hovertemplate=(
                    f"<b>{segment.label}</b><br>Start address: {segment.start}<br>"
                    f"Size: {segment.size} units<br>Source block: {segment.source_block}<extra></extra>"
                ),
                showlegend=False,
            )
        )
    fig.update_layout(
        title=title,
        barmode="overlay",
        height=210,
        margin={"l": 15, "r": 15, "t": 50, "b": 45},
        xaxis={"title": "Memory address (units)", "range": [0, result.total_memory], "showgrid": True},
        yaxis={"showticklabels": False, "fixedrange": True},
        plot_bgcolor="white",
        paper_bgcolor="white",
        font={"family": "DM Sans", "color": "#24364b"},
    )
    return fig


def result_summary_frame(results):
    rows = []
    for algorithm, result in results.items():
        rows.append(
            {
                "Algorithm": algorithm,
                "Allocated": f"{result.allocation_successes}/{len(result.process_sizes)}",
                "Allocation rate": f"{result.allocation_success_rate_pct:.1f}%",
                "Memory used": f"{result.allocated_process_memory} / {result.total_memory}",
                "Free memory": result.remaining_memory,
                "Internal fragmentation": result.internal_fragmentation,
                "External fragmentation": (
                    f"{result.external_fragmentation_pct:.1f}%"
                    if result.mode == "Dynamic Partitioning"
                    else "Not applied (fixed mode)"
                ),
                "Fit checks": result.candidate_scans,
                "Runtime": f"{result.elapsed_seconds * 1000:.3f} ms",
            }
        )
    return pd.DataFrame(rows)


def trace_frame(result):
    rows = []
    for item in result.trace:
        rows.append(
            {
                "Process": item.process_id,
                "Request size": item.process_size,
                "Status": item.status,
                "Selected block": f"B{item.allocated_block}" if item.allocated_block else "—",
                "Start address": item.allocated_address if item.allocated_address is not None else "—",
                "Selected hole / partition": item.selected_hole_size if item.selected_hole_size is not None else "—",
                "Residual hole": item.remaining_in_hole if item.remaining_in_hole is not None else "—",
                "Internal fragmentation": item.internal_fragmentation,
                "Explanation": item.reason,
            }
        )
    return pd.DataFrame(rows)


blocks_default, processes_default = sample_scenario()

with st.sidebar:
    st.markdown("## Simulation setup")
    st.caption("Enter memory block capacities and process sizes.")
    blocks_raw = st.text_area(
        "Memory blocks (in units)",
        value=", ".join(map(str, blocks_default)),
        height=85,
        help="Separate positive whole numbers with commas, spaces or new lines.",
    )
    processes_raw = st.text_area(
        "Process sizes (in units)",
        value=", ".join(map(str, processes_default)),
        height=85,
        help="Processes are allocated in the order entered: P1, P2, P3, ...",
    )
    mode = st.selectbox(
        "Allocation model",
        ALLOCATION_MODES,
        index=0,
        help=(
            "Dynamic partitions split a selected hole. Fixed partitions reserve an entire block "
            "and can therefore produce internal fragmentation."
        ),
    )
    selected_algorithm = st.selectbox("Detailed trace", ALGORITHMS, index=0)
    run_clicked = st.button("Run simulation", type="primary", use_container_width=True)
    st.markdown("---")
    st.markdown("**Reference input from the capstone brief**")
    st.code("Blocks:   100, 500, 200, 300, 600\nProcesses: 212, 417, 112, 426", language="text")
    st.caption("Tip: change the allocation model to compare internal and external fragmentation.")

st.markdown(
    """
    <div class="hero">
      <div class="hero-kicker">Operating Systems · Memory Management</div>
      <div class="hero-title">Memory Allocation Simulator</div>
      <p class="hero-copy">Explore how First Fit, Best Fit and Worst Fit place processes in memory. Inspect every allocation decision, visualize the address space, and compare utilization, fragmentation and search effort.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if run_clicked or "simulation_results" not in st.session_state:
    try:
        memory_blocks = parse_integer_list(blocks_raw, "Memory blocks")
        process_sizes = parse_integer_list(processes_raw, "Process sizes")
        results = compare_algorithms(memory_blocks, process_sizes, mode)
        st.session_state["simulation_results"] = results
        st.session_state["simulation_inputs"] = (memory_blocks, process_sizes, mode)
        st.session_state["selected_algorithm"] = selected_algorithm
    except InputValidationError as exc:
        st.error(str(exc))
        st.stop()

# Always use the latest editor values when the user explicitly runs a simulation.
results = st.session_state["simulation_results"]
active_inputs = st.session_state["simulation_inputs"]
active_mode = active_inputs[2]
active_algorithm = selected_algorithm
active_result = results[active_algorithm]

if active_mode != "Dynamic Partitioning":
    st.info(
        "Fixed partitioning reserves the entire selected block. Unused capacity inside an allocated partition is counted as internal fragmentation; free, unallocated partitions are shown separately."
    )
else:
    st.info(
        "Dynamic partitioning splits a free hole to fit a process. Internal fragmentation is therefore zero in this model; external fragmentation is summarized from the remaining separate free holes."
    )

summary = active_result
metric_cols = st.columns(5)
metric_cols[0].metric("Processes allocated", f"{summary.allocation_successes}/{len(summary.process_sizes)}")
metric_cols[1].metric("Memory utilization", f"{summary.memory_utilization_pct:.1f}%")
metric_cols[2].metric("Free memory", f"{summary.remaining_memory:,} units")
metric_cols[3].metric("Internal fragmentation", f"{summary.internal_fragmentation:,} units")
metric_cols[4].metric(
    "External fragmentation" if active_mode == "Dynamic Partitioning" else "External fragmentation (fixed mode)",
    f"{summary.external_fragmentation_pct:.1f}%" if active_mode == "Dynamic Partitioning" else "Not applied",
)

st.markdown("### Algorithm comparison")
st.markdown('<div class="section-note">All three algorithms receive the same memory blocks, process sequence and allocation model.</div>', unsafe_allow_html=True)
comparison = result_summary_frame(results)
st.dataframe(comparison, use_container_width=True, hide_index=True)

# Comparison plots use unrounded numeric values; formatted strings are only for the table.
chart_data = pd.DataFrame(
    [
        {
            "Algorithm": name,
            "Allocated processes": result.allocation_successes,
            "Memory utilization (%)": result.memory_utilization_pct,
            "Internal fragmentation (units)": result.internal_fragmentation,
            "External fragmentation (%)": result.external_fragmentation_pct,
            "Fit checks": result.candidate_scans,
        }
        for name, result in results.items()
    ]
)
chart_left, chart_right = st.columns(2)
with chart_left:
    fig_alloc = px.bar(
        chart_data,
        x="Algorithm",
        y="Allocated processes",
        text="Allocated processes",
        title="Allocation success by algorithm",
    )
    fig_alloc.update_traces(marker_color="#1f7891", textposition="outside")
    fig_alloc.update_layout(height=330, margin={"l": 10, "r": 10, "t": 55, "b": 10}, yaxis_title="Number of processes")
    st.plotly_chart(fig_alloc, use_container_width=True)
with chart_right:
    frag_column = "Internal fragmentation (units)" if active_mode == "Fixed Partitioning" else "External fragmentation (%)"
    fig_frag = px.bar(
        chart_data,
        x="Algorithm",
        y=frag_column,
        text_auto=".1f",
        title=f"{frag_column} by algorithm",
    )
    fig_frag.update_traces(marker_color="#d18b36", textposition="outside")
    fig_frag.update_layout(height=330, margin={"l": 10, "r": 10, "t": 55, "b": 10})
    st.plotly_chart(fig_frag, use_container_width=True)

st.markdown("---")
tab_map, tab_trace, tab_metrics, tab_concepts = st.tabs(
    ["Memory map", "Allocation trace", "Performance details", "Concept guide"]
)

with tab_map:
    st.markdown(f"### {active_algorithm} · {active_mode}")
    st.plotly_chart(build_memory_figure(active_result, "Final memory layout"), use_container_width=True)
    legend_cols = st.columns(3)
    legend_cols[0].markdown("🟦 **Allocated process**")
    legend_cols[1].markdown("⬜ **Free memory**")
    legend_cols[2].markdown("🟨 **Internal fragmentation**")
    if active_result.remaining_holes:
        hole_df = pd.DataFrame(
            [
                {
                    "Free region": f"H{i}",
                    "Source block": f"B{hole.source_block}",
                    "Start address": hole.start,
                    "Size": hole.size,
                    "End address": hole.start + hole.size - 1,
                }
                for i, hole in enumerate(active_result.remaining_holes, start=1)
            ]
        )
        st.markdown("#### Remaining free memory")
        st.dataframe(hole_df, use_container_width=True, hide_index=True)
    else:
        st.success("No free holes remain in the simulated address space.")

with tab_trace:
    st.markdown("### Step-by-step allocation trace")
    st.caption("The simulator processes P1, P2, P3, ... in the exact order entered.")
    st.dataframe(trace_frame(active_result), use_container_width=True, hide_index=True)
    failed = [item for item in active_result.trace if item.status != "Allocated"]
    if failed:
        for item in failed:
            if item.reason.startswith("External fragmentation"):
                st.warning(f"{item.process_id} could not be allocated: {item.reason}")
            else:
                st.error(f"{item.process_id} could not be allocated: {item.reason}")
    else:
        st.success("Every process in this workload was allocated successfully.")

with tab_metrics:
    st.markdown("### Performance and memory accounting")
    detail_cols = st.columns(4)
    detail_cols[0].metric("Candidate checks", f"{active_result.candidate_scans:,}")
    detail_cols[1].metric("Execution time", f"{active_result.elapsed_seconds * 1000:.4f} ms")
    detail_cols[2].metric("Largest free hole", f"{active_result.largest_free_hole:,} units")
    detail_cols[3].metric("Free-hole count", str(active_result.free_hole_count))
    st.markdown("#### Memory accounting")
    accounting = pd.DataFrame(
        [
            {"Component": "Allocated process memory", "Units": active_result.allocated_process_memory},
            {"Component": "Internal fragmentation", "Units": active_result.internal_fragmentation},
            {"Component": "Remaining free memory", "Units": active_result.remaining_memory},
            {"Component": "Total memory", "Units": active_result.total_memory},
        ]
    )
    st.dataframe(accounting, use_container_width=True, hide_index=True)
    st.caption("Invariant: allocated process memory + internal fragmentation + free memory = total memory.")
    st.markdown("#### Algorithmic search effort")
    fig_checks = px.bar(chart_data, x="Algorithm", y="Fit checks", text="Fit checks", title="Free-hole candidates inspected")
    fig_checks.update_traces(marker_color="#456a8a", textposition="outside")
    fig_checks.update_layout(height=300, margin={"l": 10, "r": 10, "t": 55, "b": 10})
    st.plotly_chart(fig_checks, use_container_width=True)
    st.caption("Fit checks are a stable, input-dependent measure of search effort. Runtime is measured locally and can vary with machine load and interpreter overhead.")

with tab_concepts:
    st.markdown("### Allocation strategies")
    st.markdown(
        "**First Fit** scans free regions from the beginning and selects the first region large enough for the process. It can stop as soon as it finds a match."
    )
    st.markdown(
        "**Best Fit** examines the available free regions and selects the smallest region that can satisfy the request. It aims to leave the smallest immediate remainder."
    )
    st.markdown(
        "**Worst Fit** examines the available free regions and selects the largest region that can satisfy the request. It leaves a larger remainder in the selected region."
    )
    st.markdown("### Fragmentation models")
    st.markdown(
        "**Dynamic partitioning:** the chosen free hole is split into an allocated process segment and a residual free hole. Internal fragmentation is zero in this idealized model. External fragmentation is summarized with `1 - (largest free hole / total free memory)`, expressed as a percentage. A failed request is explicitly marked as externally fragmented when total free memory is sufficient but no individual hole is large enough."
    )
    st.markdown(
        "**Fixed partitioning:** one complete partition is reserved for each allocated process. The unused capacity inside that partition is internal fragmentation. Unallocated partitions remain free; the classic external-fragmentation measure is not applied in this mode."
    )
    st.markdown("### Assumptions")
    st.markdown(
        "- Memory blocks are laid out consecutively in one simulated address space.\n"
        "- Processes are allocated in input order; processes are not moved or compacted after allocation.\n"
        "- This is a teaching simulation, not a live operating-system allocator.\n"
        "- The model does not simulate address translation, paging, protection or concurrent allocation."
    )

# Downloadable evidence from the current run.
export_rows = []
for algorithm, result in results.items():
    for record in result.trace:
        export_rows.append(
            {
                "algorithm": algorithm,
                "mode": active_mode,
                "process_id": record.process_id,
                "process_size": record.process_size,
                "status": record.status,
                "allocated_block": record.allocated_block,
                "address": record.allocated_address,
                "reason": record.reason,
            }
        )
export_df = pd.DataFrame(export_rows)
st.download_button(
    "Download allocation results (CSV)",
    data=export_df.to_csv(index=False).encode("utf-8"),
    file_name="memory_allocation_results.csv",
    mime="text/csv",
)

st.markdown("---")
st.markdown(
    '<div class="small-muted">Memory Allocation Simulator · Operating Systems Capstone · Python implementation</div>',
    unsafe_allow_html=True,
)
