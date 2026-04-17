from __future__ import annotations
from specguard.state import SpecGuardState, NodeOutcome
from specguard.llm import build_cached_spec_content, claude_analyze, parse_llm_json
from specguard.models.reports import QualityReport, SpecIssue

SYSTEM_PROMPT = """You are an expert in LLM agent specification quality review.
Your job is to analyze agent specifications (system prompts, tool schemas, behavior docs)
and identify quality issues that will cause agent failures in production.

Focus specifically on:
- AMBIGUITY: vague terms like "fast", "appropriate", "reasonable" with no measurable definition
- MISSING_CONSTRAINT: behaviors that should be constrained but aren't (e.g., output length, tone, refusal conditions)
- CONFLICTING_INSTRUCTION: two instructions that contradict each other
- INCOMPLETE_TOOL_SCHEMA: tool definitions missing parameter descriptions, return types, or error cases
- MISSING_EDGE_CASE: scenarios not covered (empty input, API failure, malformed data, etc.)

Return ONLY valid JSON matching this exact schema (no markdown, no explanation):
{
  "overall_score": <float 0-100>,
  "grade": <"A"|"B"|"C"|"D"|"F">,
  "analysis_summary": "<2-3 sentence summary>",
  "issues": [
    {
      "issue_type": "<ambiguity|missing_constraint|conflicting_instruction|incomplete_tool_schema|missing_edge_case|other>",
      "severity": "<high|medium|low>",
      "location": "<where in the spec>",
      "description": "<what the issue is>",
      "suggested_fix": "<concrete recommendation>"
    }
  ],
  "suggested_clarifications": ["<question 1>", "<question 2>"]
}"""


def spec_quality_node(state: SpecGuardState) -> SpecGuardState:
    if not state.run_phase1 or not state.phase1_input:
        state.node_outcome = NodeOutcome.SKIPPED
        return state

    inp = state.phase1_input
    spec_text = inp.combined_spec_text()
    if not spec_text.strip():
        state.node_outcome = NodeOutcome.FAILURE
        state.error_message = "Phase 1: no spec content provided"
        return state

    # Build cached content once — stored for Phase 2 and 3 to reuse
    cached = build_cached_spec_content(spec_text)
    state.spec_text = spec_text
    state.cached_spec_content = cached

    user_query = f"""Analyze the agent specification above for quality issues.
Agent name: {inp.agent_name}
Tool count: {len(inp.tool_schemas)}

Return JSON matching the schema exactly."""

    try:
        raw = claude_analyze(SYSTEM_PROMPT, cached, user_query)
        data = parse_llm_json(raw)
        issues = [SpecIssue(**i) for i in data.get("issues", [])]
        issue_counts = {}
        for iss in issues:
            issue_counts[iss.issue_type] = issue_counts.get(iss.issue_type, 0) + 1
        state.quality_report = QualityReport(
            agent_name=inp.agent_name,
            overall_score=float(data.get("overall_score", 0)),
            grade=data.get("grade", "F"),
            issues=issues,
            issue_count_by_type=issue_counts,
            suggested_clarifications=data.get("suggested_clarifications", []),
            analysis_summary=data.get("analysis_summary", ""),
        )
        state.node_outcome = NodeOutcome.SUCCESS
    except Exception as e:
        state.node_outcome = NodeOutcome.FAILURE
        state.error_message = f"Phase 1 error: {e}"

    return state
