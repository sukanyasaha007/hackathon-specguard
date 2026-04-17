# SpecGuard — Product Requirements Document

## Overview
SpecGuard is a Streamlit-based web application that brings automated spec compliance checking to agentic AI development teams. It runs three sequential analysis phases and produces actionable reports with scores, specific issues, and suggested fixes.

## Target Users
- **Primary**: Senior AI/ML engineers building LLM agents, RAG pipelines, MCP servers
- **Secondary**: Engineering teams doing spec-driven AI development
- **Pain point**: "We built it, but it doesn't match what was spec'd — and we only found out in production"

## User Stories

### Phase 1: Spec Quality
- As an AI engineer, I want to paste my system prompt and get a quality score so I can fix ambiguities before writing any code
- As an AI engineer, I want to upload tool schemas and see incomplete parameter definitions flagged so I don't discover them during tool calling
- As a team lead, I want a list of clarifying questions generated so I can fill spec gaps before sprint planning

### Phase 2: Drift Detection
- As an AI engineer, I want to upload my agent codebase and see which spec features are not implemented so I can prioritize remaining work
- As a code reviewer, I want to see which code behaviors are not in the spec so I can identify undocumented features or scope creep
- As an engineer, I want to see AST-extracted code entities so I know the analyzer actually read my code

### Phase 3: Eval Coverage
- As an AI engineer, I want to upload my test files and see which acceptance criteria have zero test coverage so I know what evals to write next
- As a team lead, I want a coverage percentage so I can set a quality gate before shipping

### Summary Dashboard
- As a user, I want a single-page view of all three phase results so I can assess overall spec health at a glance
- As a user, I want to download the full report as JSON so I can share it with my team or store it for later

## Acceptance Criteria

### Phase 1
- [ ] Accepts system prompt text (text area, max 10k chars)
- [ ] Accepts tool schemas as JSON file upload or text paste
- [ ] Accepts behavior/acceptance doc as text area
- [ ] Returns overall_score (0-100), grade (A-F), issue list, clarifying questions
- [ ] Issues categorized by: ambiguity, missing_constraint, conflicting_instruction, incomplete_tool_schema, missing_edge_case
- [ ] Each issue includes: severity (high/medium/low), location, description, suggested fix
- [ ] Analysis completes in under 60 seconds

### Phase 2
- [ ] Accepts Python codebase as ZIP file upload
- [ ] Extracts .py files (skips binary, >100KB files, __pycache__)
- [ ] Runs AST analysis to extract all functions and classes with docstrings
- [ ] Returns spec_coverage_pct, code_alignment_pct, list of drift items
- [ ] Each drift item includes: type (spec_not_in_code or code_not_in_spec), severity, description, references
- [ ] Analysis completes in under 90 seconds

### Phase 3
- [ ] Accepts acceptance criteria as text area
- [ ] Accepts test files as .py uploads or ZIP
- [ ] Discovers test functions (functions starting with "test")
- [ ] Returns coverage matrix: each behavior mapped to test functions with coverage status
- [ ] Coverage status: covered / partial / missing
- [ ] Returns suggested test cases for missing/partial behaviors
- [ ] Overall coverage percentage shown with progress bar

### Summary Dashboard
- [ ] Shows metric cards for all three phases (when run)
- [ ] Download button exports full report as JSON
- [ ] Gracefully handles phases that were skipped

## Non-Functional Requirements
- Anthropic API key entered via UI or environment variable
- Prompt caching used for spec documents analyzed across multiple phases
- All LLM calls include retry logic (up to 3 attempts with backoff)
- No persistent user data — all analysis is in-memory per session
