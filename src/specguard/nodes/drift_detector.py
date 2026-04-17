from __future__ import annotations
from specguard.state import SpecGuardState, NodeOutcome
from specguard.llm import build_cached_spec_content, claude_analyze, parse_llm_json
from specguard.models.reports import DriftReport, DriftItem
from specguard.rag.ingestor import SpecIngestor
from specguard.rag.retriever import SpecRetriever
from specguard.ast_analysis.python_analyzer import PythonAnalyzer
from specguard.config import Settings
import uuid

SYSTEM_PROMPT = """You are an expert in LLM agent implementation compliance.
Given an agent specification and a summary of the code implementation (from AST analysis),
identify drift between what was specified and what was implemented.

Return ONLY valid JSON matching this schema:
{
  "spec_coverage_pct": <float 0-100, % of spec behaviors found in code>,
  "code_alignment_pct": <float 0-100, % of code behaviors found in spec>,
  "analysis_summary": "<2-3 sentence summary>",
  "drift_items": [
    {
      "drift_type": "<spec_not_in_code|code_not_in_spec>",
      "description": "<what is missing or extra>",
      "spec_reference": "<section/requirement in spec>",
      "code_reference": "<function/class name or N/A>",
      "severity": "<high|medium|low>"
    }
  ]
}"""


def drift_detector_node(state: SpecGuardState) -> SpecGuardState:
    if not state.run_phase2 or not state.phase2_input:
        state.node_outcome = NodeOutcome.SKIPPED
        return state

    inp = state.phase2_input
    if not inp.code_files:
        state.node_outcome = NodeOutcome.FAILURE
        state.error_message = "Phase 2: no code files provided"
        return state

    settings = Settings.load()

    # AST analysis
    analyzer = PythonAnalyzer()
    entities = analyzer.extract_from_files(inp.code_files)
    code_summary = analyzer.summarize_for_llm(entities)
    fn_names = [e.name for e in entities if e.entity_type == "function"]
    cls_names = [e.name for e in entities if e.entity_type == "class"]

    # Ingest spec into ChromaDB for RAG (if not done by Phase 1)
    spec_text = state.spec_text
    collection_id = state.spec_collection_id
    if spec_text and not collection_id:
        collection_id = f"spec_{uuid.uuid4().hex[:8]}"
        ingestor = SpecIngestor(settings.chroma_persist_dir)
        ingestor.ingest(collection_id, spec_text)
        state.spec_collection_id = collection_id

    # RAG: fetch relevant spec sections for top code entities
    spec_context = ""
    if collection_id:
        retriever = SpecRetriever(settings.chroma_persist_dir)
        chunks = []
        for name in fn_names[:15]:
            chunks.extend(retriever.query(collection_id, name, k=2))
        spec_context = "\n---\n".join(dict.fromkeys(chunks))

    # Use cached spec from Phase 1 if available, else build fresh
    cached = state.cached_spec_content
    if not cached and spec_text:
        cached = build_cached_spec_content(spec_text)
        state.cached_spec_content = cached

    user_query = f"""Compare the agent spec (above) against this code implementation.

CODE ENTITIES (from AST analysis of {len(inp.code_files)} file(s)):
{code_summary[:3000]}

RELEVANT SPEC SECTIONS (RAG retrieval):
{spec_context[:2000] if spec_context else "(spec not ingested into RAG)"}

Agent: {inp.agent_name}
Return JSON matching the schema exactly."""

    try:
        raw = claude_analyze(SYSTEM_PROMPT, cached, user_query)
        data = parse_llm_json(raw)
        drift_items = [DriftItem(**d) for d in data.get("drift_items", [])]
        state.drift_report = DriftReport(
            agent_name=inp.agent_name,
            spec_coverage_pct=float(data.get("spec_coverage_pct", 0)),
            code_alignment_pct=float(data.get("code_alignment_pct", 0)),
            drift_items=drift_items,
            ast_functions_found=fn_names,
            ast_classes_found=cls_names,
            analysis_summary=data.get("analysis_summary", ""),
        )
        state.node_outcome = NodeOutcome.SUCCESS
    except Exception as e:
        state.node_outcome = NodeOutcome.FAILURE
        state.error_message = f"Phase 2 error: {e}"

    return state
