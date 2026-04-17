# SpecGuard — Build Checklist

## Foundation
- [x] Create project directory structure (`src/specguard/`, `docs/`, `tests/fixtures/`)
- [x] Write `requirements.txt` with pinned dependencies
- [x] Create Python 3.9 virtual environment (`/home/ukasahct/specguard_venv39`)
- [x] Install deps: anthropic, chromadb, sentence-transformers, langgraph, langchain-text-splitters, streamlit, pydantic, python-dotenv, pyyaml
- [x] Write `.env.example`

## Data Models
- [x] `src/specguard/config.py` — Settings with Pydantic + dotenv
- [x] `src/specguard/models/inputs.py` — Phase1/2/3Input models
- [x] `src/specguard/models/reports.py` — QualityReport, DriftReport, EvalCoverageReport, SpecIssue, DriftItem, BehaviorCoverage
- [x] `src/specguard/state.py` — SpecGuardState dataclass + NodeOutcome enum

## LLM Client
- [x] `src/specguard/llm.py` — `get_client()`, `build_cached_spec_content()`, `claude_analyze()` with retry, `parse_llm_json()`

## RAG Module
- [x] `src/specguard/rag/ingestor.py` — SpecIngestor (chromadb + RecursiveCharacterTextSplitter)
- [x] `src/specguard/rag/retriever.py` — SpecRetriever (chromadb query + sentence-transformers)
- [ ] Smoke test: ingest sample spec, query it, verify results

## AST Analysis
- [x] `src/specguard/ast_analysis/python_analyzer.py` — PythonAnalyzer (stdlib ast), extract_zip_python_files()
- [ ] Smoke test: parse sample_agent_code.py, verify entity extraction

## LangGraph Pipeline
- [x] `src/specguard/nodes/spec_quality.py` — Phase 1 node with SYSTEM_PROMPT + JSON parse
- [x] `src/specguard/nodes/drift_detector.py` — Phase 2 node with AST + RAG + Claude
- [x] `src/specguard/nodes/eval_coverage.py` — Phase 3 node with test extraction + Claude
- [x] `src/specguard/graph.py` — StateGraph, conditional routing, run_pipeline()
- [ ] End-to-end test: run all 3 phases with fixtures, verify report output

## Streamlit UI
- [x] `src/specguard/ui/app.py` — 4-tab layout (Spec Quality, Drift, Eval, Dashboard)
- [x] Phase 1 tab: system prompt textarea, tool schema upload, behavior docs, results display
- [x] Phase 2 tab: code ZIP upload, drift report table
- [x] Phase 3 tab: acceptance criteria textarea, test file upload, coverage matrix
- [x] Summary Dashboard: metric cards, download button
- [x] Sidebar: API key input, agent name, phase checkboxes, run button
- [ ] Launch and verify UI renders without errors
- [ ] Test golden path: Phase 1 with sample fixtures

## Test Fixtures
- [x] `tests/fixtures/sample_system_prompt.txt`
- [x] `tests/fixtures/sample_tools.json`
- [x] `tests/fixtures/sample_agent_code.py`
- [ ] Create `tests/fixtures/sample_tests.py` (test functions for Phase 3)
- [ ] Zip `sample_agent_code.py` for Phase 2 upload testing

## Hackathon Artifacts
- [x] `docs/scope.md`
- [x] `docs/prd.md`
- [x] `docs/technical_spec.md`
- [x] `docs/build_checklist.md` (this file)
- [ ] Write README.md with setup instructions and screenshots

## Submission Prep
- [ ] Initialize git repo, create public GitHub repository
- [ ] Verify `streamlit run` works end-to-end with real API key
- [ ] Record demo screenshot or short video
- [ ] Write Devpost project description
- [ ] Zip `docs/` folder for submission
