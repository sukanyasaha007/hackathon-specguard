from __future__ import annotations
from langgraph.graph import StateGraph, END
from specguard.state import SpecGuardState, NodeOutcome
from specguard.nodes.spec_quality import spec_quality_node
from specguard.nodes.drift_detector import drift_detector_node
from specguard.nodes.eval_coverage import eval_coverage_node


def _route_after_quality(state: SpecGuardState) -> str:
    if state.node_outcome == NodeOutcome.FAILURE:
        return "aggregate"
    if state.run_phase2:
        return "drift_detector"
    if state.run_phase3:
        return "eval_coverage"
    return "aggregate"


def _route_after_drift(state: SpecGuardState) -> str:
    if state.run_phase3:
        return "eval_coverage"
    return "aggregate"


def aggregate_node(state: SpecGuardState) -> SpecGuardState:
    return state


def build_graph() -> StateGraph:
    builder = StateGraph(SpecGuardState)

    builder.add_node("spec_quality", spec_quality_node)
    builder.add_node("drift_detector", drift_detector_node)
    builder.add_node("eval_coverage", eval_coverage_node)
    builder.add_node("aggregate", aggregate_node)

    builder.set_entry_point("spec_quality")

    builder.add_conditional_edges(
        "spec_quality",
        _route_after_quality,
        {
            "drift_detector": "drift_detector",
            "eval_coverage": "eval_coverage",
            "aggregate": "aggregate",
        },
    )
    builder.add_conditional_edges(
        "drift_detector",
        _route_after_drift,
        {
            "eval_coverage": "eval_coverage",
            "aggregate": "aggregate",
        },
    )
    builder.add_edge("eval_coverage", "aggregate")
    builder.add_edge("aggregate", END)

    return builder.compile()


def run_pipeline(state: SpecGuardState) -> SpecGuardState:
    graph = build_graph()
    result = graph.invoke(state)
    # LangGraph returns a dict; convert back to dataclass
    if isinstance(result, dict):
        for k, v in result.items():
            if hasattr(state, k):
                setattr(state, k, v)
        return state
    return result
