"""End-to-end pipeline test on the sample fixtures, with the Claude call stubbed out.

Exercises AST extraction, spec ingestion and retrieval (ChromaDB + sentence-transformers),
LangGraph routing across all three phases, and JSON-to-report parsing. No API key needed.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from specguard.ast_analysis.python_analyzer import PythonAnalyzer
from specguard.graph import run_pipeline
from specguard.models.inputs import Phase1Input, Phase2Input, Phase3Input
from specguard.state import NodeOutcome, SpecGuardState
import specguard.nodes.drift_detector as drift_detector
import specguard.nodes.eval_coverage as eval_coverage
import specguard.nodes.spec_quality as spec_quality

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _read(name):
    with open(os.path.join(FIXTURES, name)) as f:
        return f.read()


def _fake_claude(system_prompt, cached_content, user_query, **kwargs):
    # Route on the JSON schema each phase's system prompt asks for
    if "overall_score" in system_prompt:
        return '```json\n' + json.dumps({
            "overall_score": 72, "grade": "C",
            "issues": [{"issue_type": "ambiguity", "severity": "high", "location": "Rules",
                        "description": "'angry or frustrated' is undefined", "suggested_fix": "Define triggers"}],
            "suggested_clarifications": ["What counts as a complex issue?"],
            "analysis_summary": "stub",
        }) + '\n```'
    if "spec_coverage_pct" in system_prompt:
        return json.dumps({
            "spec_coverage_pct": 60, "code_alignment_pct": 80,
            "drift_items": [{"drift_type": "spec_not_in_code", "description": "escalate_to_human is not implemented",
                             "spec_reference": "Tools", "code_reference": "N/A", "severity": "high"}],
            "analysis_summary": "stub",
        })
    return json.dumps({
        "total_behaviors": 3, "covered_behaviors": 1, "coverage_pct": 33.3,
        "behavior_matrix": [], "missing_test_suggestions": ["test_escalates_angry_user"],
        "analysis_summary": "stub",
    })


def test_ast_extraction():
    analyzer = PythonAnalyzer()
    entities = analyzer.extract_from_files({"sample_agent_code.py": _read("sample_agent_code.py")})
    names = {e.name for e in entities}
    assert {"CustomerSupportAgent", "run", "_search", "_create_ticket"} <= names

    tests = analyzer.extract_test_functions({"sample_tests.py": _read("sample_tests.py")})
    assert len(tests) == 4


def test_all_three_phases(monkeypatch, tmp_path):
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(tmp_path))
    for node in (spec_quality, drift_detector, eval_coverage):
        monkeypatch.setattr(node, "claude_analyze", _fake_claude)

    state = SpecGuardState(
        run_phase1=True, run_phase2=True, run_phase3=True,
        phase1_input=Phase1Input(
            agent_name="demo",
            system_prompt=_read("sample_system_prompt.txt"),
            tool_schemas=json.loads(_read("sample_tools.json")),
        ),
        phase2_input=Phase2Input(agent_name="demo", code_files={"sample_agent_code.py": _read("sample_agent_code.py")}),
        phase3_input=Phase3Input(
            agent_name="demo",
            acceptance_criteria="1. Escalate angry users\n2. Create tickets for complex issues\n3. Search the KB",
            test_files={"sample_tests.py": _read("sample_tests.py")},
        ),
    )
    result = run_pipeline(state)

    assert result.node_outcome == NodeOutcome.SUCCESS, result.error_message
    assert result.quality_report.grade == "C"
    assert result.quality_report.critical_issues
    assert result.drift_report.spec_coverage_pct == 60
    assert "_create_ticket" in result.drift_report.ast_functions_found
    assert result.eval_coverage_report.coverage_pct == 33.3
