# SpecGuard: spec compliance checks for LLM agents

Teams building LLM agents write a spec (system prompt, tool schemas, behavior docs) and then an implementation, and
the two drift apart without anyone noticing until production. SpecGuard checks an agent at three points:

1. **Spec quality**, before building: flags ambiguous instructions, conflicting rules, missing edge cases and
   incomplete tool schemas, and scores the spec A–F.
2. **Implementation drift**, after building: extracts functions and classes from the Python codebase, retrieves the
   matching spec sections, and reports spec features with no code and code with no spec.
3. **Eval coverage**: maps acceptance criteria to the test functions that cover them, and suggests tests for the gaps.

Each phase returns a typed report (Pydantic), shown in a Streamlit UI and downloadable as JSON.

Built in a hackathon, April 2026.

## How it works

```
Streamlit UI (ui/app.py)
    |
    v
LangGraph pipeline (graph.py)
    ├── spec_quality    → Claude (cached spec)            → QualityReport
    ├── drift_detector  → AST + RAG over spec + Claude    → DriftReport
    └── eval_coverage   → AST test discovery + Claude     → EvalCoverageReport
                              |
                              └── ChromaDB + all-MiniLM-L6-v2 embeddings
```

- **Phases share one cached spec prefix.** The spec is wrapped in a prompt-cache block in Phase 1 and the same block
  leads every later phase's call, so Phases 2 and 3 read the spec from the cache instead of reprocessing it.
- **Code is read with the stdlib `ast` module**, not an LLM: function and class names, docstrings, decorators and
  line numbers. Uploads are capped at 50 files and 100 KB per file to bound context size.
- **Drift detection queries the spec per function.** The spec is chunked (1000 chars, 128 overlap) into ChromaDB;
  each of the first 15 functions retrieves its top 2 spec chunks, deduplicated and capped at 2000 chars in total.
- **Errors are reported, not raised.** Each phase catches its own errors, records them in the pipeline state, and the
  UI shows them as warnings; a Phase 1 failure skips the remaining phases. LLM calls retry with exponential backoff
  on rate limits.

More detail: [docs/technical_spec.md](docs/technical_spec.md). Scope and requirements: [docs/scope.md](docs/scope.md),
[docs/prd.md](docs/prd.md).

## Run it

Requires Python 3.9+ and an Anthropic API key.

```bash
pip install -r requirements.txt
cp .env.example .env        # then set ANTHROPIC_API_KEY
./run.sh                    # opens the Streamlit app
```

Sample inputs to try are in [tests/fixtures/](tests/fixtures/): a customer-support agent's system prompt, tool
schemas, code and tests. The first run downloads the embedding model.

## Tests

```bash
pip install pytest
pytest tests
```

[tests/test_pipeline.py](tests/test_pipeline.py) runs all three phases end to end on the fixtures with the Claude
call stubbed out. It covers AST extraction, spec ingestion and retrieval, LangGraph routing and report parsing,
and needs no API key.

## Layout

```
src/specguard/
├── config.py           settings from .env
├── llm.py              Claude client, prompt caching, retry, JSON parsing
├── state.py            pipeline state and node outcomes
├── graph.py            LangGraph state graph and routing
├── models/             phase inputs and report schemas
├── rag/                ChromaDB ingestion and retrieval
├── ast_analysis/       Python entity and test-function extraction
├── nodes/              one module per phase
└── ui/app.py           Streamlit app (3 phase tabs + summary dashboard)
```

## Limitations

- Python codebases only.
- Scores and coverage percentages come from the LLM's judgment; they have not been calibrated against labeled
  examples.
- Short specs fall below the API's minimum cacheable prompt length, so caching only helps for longer specs.
- Not yet wired into CI or a Git host; inputs are pasted or uploaded in the UI.
