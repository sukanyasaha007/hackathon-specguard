from __future__ import annotations
import json
import sys
import os
import io

import streamlit as st

# Make sure specguard package is importable when run directly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from specguard.state import SpecGuardState
from specguard.models.inputs import Phase1Input, Phase2Input, Phase3Input
from specguard.ast_analysis.python_analyzer import extract_zip_python_files
from specguard.graph import run_pipeline

st.set_page_config(
    page_title="SpecGuard — AI Agent Spec Compliance",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.main-header {
    font-size: 2.2rem; font-weight: 800; color: #1a1a2e;
    border-bottom: 3px solid #4f46e5; padding-bottom: 0.5rem; margin-bottom: 1.5rem;
}
.phase-header {
    font-size: 1.3rem; font-weight: 700; color: #4f46e5; margin-bottom: 1rem;
}
.score-card {
    background: #f0f4ff; border-radius: 12px; padding: 1.2rem;
    border-left: 5px solid #4f46e5; margin-bottom: 1rem;
}
.issue-high { color: #dc2626; font-weight: 600; }
.issue-medium { color: #d97706; font-weight: 600; }
.issue-low { color: #16a34a; font-weight: 600; }
.footer { color: #888; font-size: 0.8rem; text-align: center; margin-top: 2rem; }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 🛡️ SpecGuard")
    st.markdown("**AI Spec Compliance for Agentic AI Pipelines**")
    st.divider()

    api_key = st.text_input("Anthropic API Key", type="password",
                            value=os.getenv("ANTHROPIC_API_KEY", ""),
                            help="Set ANTHROPIC_API_KEY env var or paste here")
    if api_key:
        os.environ["ANTHROPIC_API_KEY"] = api_key

    agent_name = st.text_input("Agent Name", value="my-agent",
                               help="Name for reports")

    st.divider()
    st.markdown("**Phases to run:**")
    run_p1 = st.checkbox("Phase 1: Spec Quality", value=True)
    run_p2 = st.checkbox("Phase 2: Drift Detector", value=False)
    run_p3 = st.checkbox("Phase 3: Eval Coverage", value=False)

    st.divider()
    run_btn = st.button("▶ Run SpecGuard", type="primary", use_container_width=True,
                        disabled=not api_key)

    st.markdown('<div class="footer">Built for Devpost Spec-Driven Dev Hackathon 2026</div>',
                unsafe_allow_html=True)


# ── Tabs ─────────────────────────────────────────────────────────────────────

st.markdown('<div class="main-header">🛡️ SpecGuard — Agent Spec Compliance</div>',
            unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "📋 Phase 1: Spec Quality",
    "🔍 Phase 2: Drift Detector",
    "✅ Phase 3: Eval Coverage",
    "📊 Summary Dashboard",
])


# ── Phase 1 ──────────────────────────────────────────────────────────────────

with tab1:
    st.markdown('<div class="phase-header">Phase 1 — Agent Spec Quality Analyzer</div>',
                unsafe_allow_html=True)
    st.markdown("Paste your agent's system prompt, tool schemas, and behavior docs. "
                "SpecGuard will score spec quality and flag issues before you build.")

    col1, col2 = st.columns([3, 2])
    with col1:
        system_prompt = st.text_area(
            "System Prompt",
            height=220,
            placeholder="You are a helpful assistant that...",
            key="system_prompt",
        )
        behavior_docs = st.text_area(
            "Behavior / Acceptance Criteria (optional)",
            height=120,
            placeholder="- The agent should refuse off-topic requests\n- Tool calls must include error handling...",
            key="behavior_docs",
        )
    with col2:
        tool_schema_file = st.file_uploader(
            "Tool Schemas (JSON/YAML)", type=["json", "yaml", "yml"], key="tool_schema_file"
        )
        tool_schemas_raw = st.text_area(
            "Or paste tool schemas (JSON array)",
            height=160,
            placeholder='[{"name": "search", "description": "...", "parameters": {...}}]',
            key="tool_schemas_raw",
        )

    # Parse tool schemas
    tool_schemas = []
    if tool_schema_file:
        try:
            content = tool_schema_file.read().decode()
            tool_schemas = json.loads(content) if tool_schema_file.name.endswith(".json") else []
        except Exception:
            st.warning("Could not parse tool schema file.")
    elif tool_schemas_raw.strip():
        try:
            tool_schemas = json.loads(tool_schemas_raw)
        except Exception:
            st.warning("Invalid JSON in tool schemas.")

    # Store in session
    st.session_state["p1_input"] = Phase1Input(
        agent_name=agent_name,
        system_prompt=system_prompt,
        tool_schemas=tool_schemas,
        behavior_docs=behavior_docs,
    )

    # Show results
    if "quality_report" in st.session_state and st.session_state["quality_report"]:
        r = st.session_state["quality_report"]
        st.divider()
        st.markdown("### Results")

        grade_color = {"A": "🟢", "B": "🟡", "C": "🟠", "D": "🔴", "F": "🔴"}.get(r.grade, "⚪")
        c1, c2, c3 = st.columns(3)
        c1.metric("Quality Score", f"{r.overall_score:.0f}/100")
        c2.metric("Grade", f"{grade_color} {r.grade}")
        c3.metric("Issues Found", len(r.issues))

        if r.analysis_summary:
            st.info(r.analysis_summary)

        if r.issues:
            st.markdown("#### Issues")
            rows = [{"Severity": i.severity.upper(), "Type": i.issue_type,
                     "Location": i.location, "Description": i.description,
                     "Fix": i.suggested_fix} for i in r.issues]
            st.dataframe(rows, use_container_width=True, hide_index=True)

        if r.suggested_clarifications:
            with st.expander(f"💬 {len(r.suggested_clarifications)} Clarifying Questions"):
                for q in r.suggested_clarifications:
                    st.markdown(f"- {q}")


# ── Phase 2 ──────────────────────────────────────────────────────────────────

with tab2:
    st.markdown('<div class="phase-header">Phase 2 — Implementation Drift Detector</div>',
                unsafe_allow_html=True)
    st.markdown("Upload your agent's Python codebase as a ZIP. "
                "SpecGuard uses AST analysis + RAG to find spec/implementation gaps.")

    code_zip = st.file_uploader(
        "Upload Agent Codebase (.zip of .py files)", type=["zip"], key="code_zip"
    )

    code_files: dict[str, str] = {}
    if code_zip:
        code_files = extract_zip_python_files(code_zip.read())
        st.success(f"Extracted {len(code_files)} Python file(s): {', '.join(list(code_files)[:5])}")

    st.session_state["p2_input"] = Phase2Input(
        agent_name=agent_name,
        code_files=code_files,
    )

    if "drift_report" in st.session_state and st.session_state["drift_report"]:
        r = st.session_state["drift_report"]
        st.divider()
        st.markdown("### Results")

        c1, c2, c3 = st.columns(3)
        c1.metric("Spec Coverage", f"{r.spec_coverage_pct:.0f}%",
                  help="% of spec behaviors found in code")
        c2.metric("Code Alignment", f"{r.code_alignment_pct:.0f}%",
                  help="% of code behaviors found in spec")
        c3.metric("Drift Items", len(r.drift_items))

        if r.analysis_summary:
            st.info(r.analysis_summary)

        if r.drift_items:
            st.markdown("#### Drift Items")
            rows = [{"Type": d.drift_type, "Severity": d.severity.upper(),
                     "Description": d.description, "Spec Ref": d.spec_reference,
                     "Code Ref": d.code_reference} for d in r.drift_items]
            st.dataframe(rows, use_container_width=True, hide_index=True)

        with st.expander(f"🔬 AST Entities Found ({len(r.ast_functions_found)} functions, {len(r.ast_classes_found)} classes)"):
            st.markdown("**Functions:** " + ", ".join(r.ast_functions_found[:30]))
            st.markdown("**Classes:** " + ", ".join(r.ast_classes_found[:20]))


# ── Phase 3 ──────────────────────────────────────────────────────────────────

with tab3:
    st.markdown('<div class="phase-header">Phase 3 — Eval Coverage Analyzer</div>',
                unsafe_allow_html=True)
    st.markdown("Paste acceptance criteria and upload your test files. "
                "SpecGuard maps each behavior to a test function and flags gaps.")

    acceptance_criteria = st.text_area(
        "Acceptance Criteria / Expected Behaviors",
        height=180,
        placeholder="- The agent should handle empty input by asking for clarification\n- Tool failures must be retried up to 3 times\n- PII must never appear in logs",
        key="acceptance_criteria",
    )
    test_files_upload = st.file_uploader(
        "Upload Test Files (.py or .zip)", type=["py", "zip"],
        accept_multiple_files=True, key="test_files_upload"
    )

    test_files: dict[str, str] = {}
    for f in (test_files_upload or []):
        if f.name.endswith(".py"):
            test_files[f.name] = f.read().decode("utf-8", errors="replace")
        elif f.name.endswith(".zip"):
            test_files.update(extract_zip_python_files(f.read()))

    st.session_state["p3_input"] = Phase3Input(
        agent_name=agent_name,
        acceptance_criteria=acceptance_criteria,
        test_files=test_files,
    )

    if "eval_report" in st.session_state and st.session_state["eval_report"]:
        r = st.session_state["eval_report"]
        st.divider()
        st.markdown("### Results")

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Behaviors", r.total_behaviors)
        c2.metric("Covered", r.covered_behaviors)
        c3.metric("Coverage %", f"{r.coverage_pct:.0f}%")

        st.progress(r.coverage_pct / 100)

        if r.analysis_summary:
            st.info(r.analysis_summary)

        if r.behavior_matrix:
            st.markdown("#### Coverage Matrix")
            rows = [{"ID": b.behavior_id, "Status": b.coverage_status.upper(),
                     "Behavior": b.behavior_description[:80],
                     "Covered By": ", ".join(b.covered_by[:3]),
                     "Suggested Test": b.suggested_test_case[:80]}
                    for b in r.behavior_matrix]
            st.dataframe(rows, use_container_width=True, hide_index=True)

        if r.missing_test_suggestions:
            with st.expander(f"📝 {len(r.missing_test_suggestions)} Test Suggestions"):
                for s in r.missing_test_suggestions:
                    st.markdown(f"- {s}")


# ── Summary Dashboard ─────────────────────────────────────────────────────────

with tab4:
    st.markdown('<div class="phase-header">Summary Dashboard</div>',
                unsafe_allow_html=True)

    has_results = any([
        st.session_state.get("quality_report"),
        st.session_state.get("drift_report"),
        st.session_state.get("eval_report"),
    ])

    if not has_results:
        st.info("Run SpecGuard from the sidebar to see the summary dashboard.")
    else:
        c1, c2, c3 = st.columns(3)
        qr = st.session_state.get("quality_report")
        dr = st.session_state.get("drift_report")
        er = st.session_state.get("eval_report")

        with c1:
            if qr:
                st.markdown("### Phase 1: Spec Quality")
                st.metric("Score", f"{qr.overall_score:.0f}/100")
                st.metric("Grade", qr.grade)
                st.metric("Issues", len(qr.issues))
            else:
                st.markdown("### Phase 1")
                st.caption("Not run")

        with c2:
            if dr:
                st.markdown("### Phase 2: Drift")
                st.metric("Spec Coverage", f"{dr.spec_coverage_pct:.0f}%")
                st.metric("Code Alignment", f"{dr.code_alignment_pct:.0f}%")
                st.metric("Drift Items", len(dr.drift_items))
            else:
                st.markdown("### Phase 2")
                st.caption("Not run")

        with c3:
            if er:
                st.markdown("### Phase 3: Eval Coverage")
                st.metric("Coverage", f"{er.coverage_pct:.0f}%")
                st.metric("Behaviors", f"{er.covered_behaviors}/{er.total_behaviors}")
            else:
                st.markdown("### Phase 3")
                st.caption("Not run")

        st.divider()
        # Download full report
        full_report = {}
        if qr:
            full_report["phase1_quality"] = json.loads(qr.model_dump_json())
        if dr:
            full_report["phase2_drift"] = json.loads(dr.model_dump_json())
        if er:
            full_report["phase3_eval_coverage"] = json.loads(er.model_dump_json())

        st.download_button(
            "⬇️ Download Full Report (JSON)",
            data=json.dumps(full_report, indent=2, default=str),
            file_name=f"specguard_{agent_name}_report.json",
            mime="application/json",
        )


# ── Run pipeline ─────────────────────────────────────────────────────────────

if run_btn:
    if not os.getenv("ANTHROPIC_API_KEY"):
        st.error("Please enter your Anthropic API key in the sidebar.")
    elif not run_p1 and not run_p2 and not run_p3:
        st.error("Select at least one phase to run.")
    else:
        p1 = st.session_state.get("p1_input", Phase1Input(agent_name=agent_name))
        p2 = st.session_state.get("p2_input", Phase2Input(agent_name=agent_name))
        p3 = st.session_state.get("p3_input", Phase3Input(agent_name=agent_name))

        state = SpecGuardState(
            run_phase1=run_p1,
            run_phase2=run_p2,
            run_phase3=run_p3,
            phase1_input=p1 if run_p1 else None,
            phase2_input=p2 if run_p2 else None,
            phase3_input=p3 if run_p3 else None,
        )

        with st.spinner("Running SpecGuard analysis..."):
            try:
                result = run_pipeline(state)
                # Handle both dataclass and dict returns from LangGraph
                if isinstance(result, dict):
                    qr = result.get("quality_report")
                    dr = result.get("drift_report")
                    er = result.get("eval_coverage_report")
                    err_msg = result.get("error_message", "")
                else:
                    qr = result.quality_report
                    dr = result.drift_report
                    er = result.eval_coverage_report
                    err_msg = result.error_message

                st.session_state["quality_report"] = qr
                st.session_state["drift_report"] = dr
                st.session_state["eval_report"] = er

                if err_msg:
                    st.warning(f"Partial error: {err_msg}")

                if qr or dr or er:
                    st.success("✅ Analysis complete! Check the tabs for results.")
                    st.rerun()
            except Exception as e:
                st.error(f"Pipeline error: {e}")
