from __future__ import annotations
import json
from specguard.state import SpecGuardState, NodeOutcome
from specguard.llm import build_cached_spec_content, claude_analyze, parse_llm_json
from specguard.models.reports import EvalCoverageReport, BehaviorCoverage
from specguard.ast_analysis.python_analyzer import PythonAnalyzer

SYSTEM_PROMPT = """You are an expert in LLM agent evaluation and testing.
Given acceptance criteria / expected behaviors and the list of existing test functions,
analyze the eval coverage: which behaviors are tested, which are missing?

Return ONLY valid JSON matching this schema:
{
  "total_behaviors": <int>,
  "covered_behaviors": <int>,
  "coverage_pct": <float 0-100>,
  "analysis_summary": "<2-3 sentence summary>",
  "behavior_matrix": [
    {
      "behavior_id": "<B001, B002, ...>",
      "behavior_description": "<the behavior from the spec>",
      "covered_by": ["<test_function_name>"],
      "coverage_status": "<covered|partial|missing>",
      "suggested_test_case": "<specific test to write if missing/partial>"
    }
  ],
  "missing_test_suggestions": ["<actionable test suggestion 1>", "..."]
}"""


def eval_coverage_node(state: SpecGuardState) -> SpecGuardState:
    if not state.run_phase3 or not state.phase3_input:
        state.node_outcome = NodeOutcome.SKIPPED
        return state

    inp = state.phase3_input
    if not inp.acceptance_criteria.strip():
        state.node_outcome = NodeOutcome.FAILURE
        state.error_message = "Phase 3: no acceptance criteria provided"
        return state

    # Extract test function names
    analyzer = PythonAnalyzer()
    test_fn_names = analyzer.extract_test_functions(inp.test_files)

    # Build or reuse cached spec content
    cached = state.cached_spec_content
    if not cached:
        cached = build_cached_spec_content(inp.acceptance_criteria)
        state.cached_spec_content = cached

    user_query = f"""Analyze eval coverage for this agent.

ACCEPTANCE CRITERIA / EXPECTED BEHAVIORS:
{inp.acceptance_criteria[:3000]}

EXISTING TEST FUNCTIONS FOUND ({len(test_fn_names)} total):
{json.dumps(test_fn_names[:50], indent=2)}

Agent: {inp.agent_name}
Return JSON matching the schema exactly."""

    try:
        raw = claude_analyze(SYSTEM_PROMPT, cached, user_query)
        data = parse_llm_json(raw)
        behavior_matrix = [BehaviorCoverage(**b) for b in data.get("behavior_matrix", [])]
        state.eval_coverage_report = EvalCoverageReport(
            agent_name=inp.agent_name,
            total_behaviors=int(data.get("total_behaviors", 0)),
            covered_behaviors=int(data.get("covered_behaviors", 0)),
            coverage_pct=float(data.get("coverage_pct", 0)),
            behavior_matrix=behavior_matrix,
            missing_test_suggestions=data.get("missing_test_suggestions", []),
            analysis_summary=data.get("analysis_summary", ""),
        )
        state.node_outcome = NodeOutcome.SUCCESS
    except Exception as e:
        state.node_outcome = NodeOutcome.FAILURE
        state.error_message = f"Phase 3 error: {e}"

    return state
