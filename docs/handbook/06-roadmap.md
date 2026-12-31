# Roadmap and acceptance criteria

This roadmap describes the intended delivery sequence. Status must be checked against the repository before being changed to Implemented.

## Batch 0 — Align and baseline
**Status: Partially implemented**
- Agree on normalized entity and relationship interfaces.
- Confirm package entry points and current test baseline.
- Record open architecture decisions and split contributor ownership.

**Acceptance:** both contributors can install the project, run pytest, and explain the current data flow.

## Batch 1 — Repository ingestion
**Status: Partially implemented**
- Discover source files deterministically.
- Apply ignore/exclusion rules.
- Detect supported languages and report unsupported files.
- Produce a repository manifest with file metadata and diagnostics.

**Acceptance:** tests cover file discovery, exclusions, language detection, and failure cases.

## Batch 2 — Parsing and extraction
**Status: Partially implemented**
- Parse Java and Python with Tree-sitter.
- Extract useful declarations, imports, calls, and source spans.
- Preserve parse errors and language-specific metadata.
- Normalize extracted records into shared models.

**Acceptance:** representative fixtures for both languages produce stable normalized entities and source locations.

## Batch 3 — Relationships and repository graph
**Status: Planned**
- Build stable entity identifiers.
- Resolve relationships where evidence is available.
- Store nodes and edges in a lightweight in-memory graph (NetworkX is a candidate).
- Preserve provenance and unresolved references.

**Acceptance:** tests verify graph construction, relationship direction, provenance, and unresolved symbols.

## Batch 4 — Retrieval and local LLM
**Status: Planned**
- Implement deterministic symbol/file retrieval first.
- Add a local model provider boundary.
- Evaluate Ollama as a runtime and select a model after checking hardware, quality, and license.
- Build context with source references and token limits.

**Acceptance:** source code and prompts remain local; responses cite retrieved evidence and admit uncertainty.

## Batch 5 — User capabilities
**Status: Planned**
- Developer onboarding: explain repository structure, components, and execution paths.
- Guided bug investigation: gather evidence, trace relevant code, and propose hypotheses.
- Do not autonomously edit source code in the MVP.

**Acceptance:** end-to-end tests or controlled evaluation cases demonstrate useful answers with file/line evidence.

## Batch 6 — Packaging and release
**Status: Partially implemented**
- Validate package metadata and CLI entry point.
- Build wheel and source distribution.
- Test installation in a clean environment.
- Document setup, supported languages, local model setup, limitations, and privacy behavior.

**Acceptance:** clean install can index a sample repository and run the documented MVP workflows.

## Post-MVP candidates
- More language adapters.
- More accurate cross-file and cross-language symbol resolution.
- Semantic/vector retrieval and richer graph retrieval.
- Pull-request change impact and review assistance.
- Persistent indexes and optional integrations.

These are candidates, not MVP commitments.
