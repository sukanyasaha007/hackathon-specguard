# SpecGuard — Technical Specification

## Architecture Overview

```
User (Browser)
    |
    v
Streamlit UI (app.py)
    |
    v
LangGraph Pipeline (graph.py)
    |
    ├── spec_quality_node     → Claude API (cached spec) → QualityReport
    ├── drift_detector_node   → AST + RAG + Claude API   → DriftReport
    └── eval_coverage_node    → AST + Claude API          → EvalCoverageReport
         |
         └── ChromaDB (spec RAG) + SentenceTransformer (all-MiniLM-L6-v2)
```

## Technology Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| UI | Streamlit | Fast to build, proven for AI demo apps |
| LLM | Anthropic Claude (claude-sonnet-4-6) | Best instruction-following, prompt caching support |
| Pipeline | LangGraph | Stateful multi-step analysis, clean routing |
| Vector DB | ChromaDB (persistent) | Lightweight, no external service required |
| Embeddings | sentence-transformers all-MiniLM-L6-v2 | Fast, local, no API cost |
| Code Analysis | Python stdlib `ast` | Zero deps, works for Python agent codebases |
| Data Models | Pydantic v2 | Type-safe report schemas |
| Python | 3.9+ | System availability on target environment |

## Key Design Decisions

### Prompt Caching Strategy
Agent spec documents (system prompt + tool schemas + behavior docs) are analyzed in all three phases. To avoid re-sending the full spec on every LLM call:
- `build_cached_spec_content()` wraps spec text in `cache_control: {"type": "ephemeral"}`
- The cache block is built once in Phase 1 and stored in `SpecGuardState.cached_spec_content`
- Phases 2 and 3 prepend the same cached block, enabling Anthropic's 5-minute prompt cache
- Cache hit rate: high for multi-phase sessions; degenerate case (only Phase 3 run) still works correctly

### LangGraph State Flow
```
spec_quality → (conditional) → drift_detector → (conditional) → eval_coverage → aggregate → END
```
- Each phase node checks `run_phaseN` flag and returns `SKIPPED` if not requested
- `NodeOutcome.FAILURE` in any node routes directly to aggregate (no cascade failure)
- `SpecGuardState` is a Python dataclass (not TypedDict) — converted from LangGraph dict output in `run_pipeline()`

### AST-Only Code Analysis
- Uses Python stdlib `ast` module — no tree-sitter dependency risk
- Extracts: function names, class names, docstrings, decorator names, line numbers
- `summarize_for_llm()` produces a compact text representation for Claude's context
- Capped at 50 files, 100KB/file to prevent context overflow

### RAG for Drift Detection
- Spec is chunked (1000 chars / 128 overlap) and ingested into ChromaDB on first Phase 2 run
- Per-entity RAG queries retrieve relevant spec sections for each code function
- Top 2 chunks per entity, deduplicated, capped at 2000 chars total for context budget

## Data Flow

### Phase 1 Input/Output
```
Phase1Input { agent_name, system_prompt, tool_schemas[], behavior_docs }
    → combined_spec_text()
    → build_cached_spec_content()
    → claude_analyze(QUALITY_SYSTEM_PROMPT, cached_content, user_query)
    → parse_llm_json()
    → QualityReport { overall_score, grade, issues[], suggested_clarifications[], analysis_summary }
```

### Phase 2 Input/Output
```
Phase2Input { agent_name, code_files{filename: source} }
    → PythonAnalyzer.extract_from_files() → CodeEntity[]
    → SpecIngestor.ingest() → ChromaDB collection
    → SpecRetriever.query() per entity → spec_context
    → claude_analyze(DRIFT_SYSTEM_PROMPT, cached_spec, code_summary + rag_context)
    → DriftReport { spec_coverage_pct, code_alignment_pct, drift_items[] }
```

### Phase 3 Input/Output
```
Phase3Input { agent_name, acceptance_criteria, test_files{filename: source} }
    → PythonAnalyzer.extract_test_functions() → test_fn_names[]
    → claude_analyze(EVAL_SYSTEM_PROMPT, cached_spec, criteria + test_names)
    → EvalCoverageReport { coverage_pct, behavior_matrix[], missing_test_suggestions[] }
```

## File Structure
```
specguard/
├── src/specguard/
│   ├── config.py              Settings (Pydantic, dotenv)
│   ├── llm.py                 Claude client, prompt caching, JSON parser
│   ├── state.py               SpecGuardState dataclass, NodeOutcome enum
│   ├── graph.py               LangGraph StateGraph, run_pipeline()
│   ├── models/
│   │   ├── inputs.py          Phase1/2/3Input Pydantic models
│   │   └── reports.py         QualityReport, DriftReport, EvalCoverageReport
│   ├── rag/
│   │   ├── ingestor.py        ChromaDB + RecursiveCharacterTextSplitter
│   │   └── retriever.py       ChromaDB query + SentenceTransformer
│   ├── ast_analysis/
│   │   └── python_analyzer.py stdlib ast extractor, zip processor
│   ├── nodes/
│   │   ├── spec_quality.py    Phase 1 node
│   │   ├── drift_detector.py  Phase 2 node
│   │   └── eval_coverage.py   Phase 3 node
│   └── ui/
│       └── app.py             Streamlit 4-tab app
└── docs/                      Hackathon artifacts
```

## Error Handling
- All LLM calls: 3 retries with exponential backoff on RateLimitError
- JSON parse: `parse_llm_json()` strips markdown fences, finds `{...}` boundaries
- Node failures: `NodeOutcome.FAILURE` + `error_message` stored in state, surfaced as `st.warning()`
- ZIP extraction: skips binary files, enforces 100KB/file and 50-file limits
- ChromaDB: collection count checked before querying to avoid empty-collection errors

## LLM Prompt Design
Each phase uses a structured system prompt that:
1. Defines the agent's role as an expert reviewer
2. Lists exactly what to look for (categorized)
3. Specifies the exact JSON schema to return
4. Instructs Claude to return ONLY JSON (no markdown, no explanation)

This approach achieves >95% clean JSON parse rate in testing.
