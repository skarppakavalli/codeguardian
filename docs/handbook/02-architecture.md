# 2. System architecture

## 2.1 Architectural principles

1. Parse source deterministically before asking an LLM to reason about it.
2. Keep language-specific syntax handling at the edges.
3. Normalize extracted facts into shared models.
4. Build explicit relationships from extracted entities; do not assume an AST is already a knowledge graph.
5. Keep the LLM behind a provider interface and make local inference the MVP deployment mode.
6. Preserve evidence provenance from file and source span through retrieval and final response.
7. Keep the MVP modular without prematurely introducing distributed services or databases.

## 2.2 Current repository snapshot

**Observed in the repository on 2026-12-31:**

- Python package uses a `src/` layout.
- `pyproject.toml` declares Python >=3.12, Pydantic, Tree-sitter core, Tree-sitter Java and Python grammars, and a `codeguardian` console-script entry point.
- Existing package areas include `ingestion/`, `models/`, and `parsers/`.
- Tests include common models, repository ingestion, Java and Python parser/extractor tests, plus parser/ingestion test folders.
- The README is currently a placeholder.

This snapshot does not claim that the console-script target or all package workflows are fully functional. Confirm by running tests and a clean install.

## 2.3 Target MVP architecture

The intended high-level flow is:

1. **Repository scanner** discovers files, applies ignore rules and records metadata.
2. **Language registry** maps file extensions/language identifiers to supported parser adapters.
3. **Tree-sitter parser** creates syntax trees and parse diagnostics.
4. **Language extractor** converts relevant syntax nodes into normalized entities and references.
5. **Normalizer** enforces shared entity contracts across languages.
6. **Relationship builder** creates explicit links such as contains, imports, calls, inherits, and references when extraction can support them.
7. **Repository graph/index** stores entities, relationships, source spans and lookup indexes.
8. **Retriever** selects relevant graph facts and source snippets for a user question.
9. **Context builder** assembles bounded, provenance-preserving context.
10. **Local LLM adapter** sends the context to a model running locally (initial integration planned around Ollama).
11. **Feature layer** produces onboarding or guided investigation responses with evidence and uncertainty.

See the editable diagrams in `docs/diagrams/`.

## 2.4 Component responsibilities

| Component | Responsibility | Boundary |
|---|---|---|
| Ingestion | Discover files, apply exclusions, identify language and collect metadata | Does not interpret program semantics |
| Parser registry | Select parser adapter by language | Does not contain feature logic |
| Parser adapter | Parse source into Tree-sitter syntax tree and diagnostics | Does not call an LLM |
| Extractor | Extract declarations, imports, calls and source spans | Language-specific |
| Shared models | Represent normalized code entities and relationships | Language-neutral where possible |
| Relationship builder | Connect entities using extracted facts | Must preserve confidence/source |
| Graph/index | Store and query repository structure | Initial storage implementation to be decided |
| Retriever | Select useful code/evidence for a query | No unsupported claims |
| Context builder | Enforce token/context budget and preserve provenance | Does not invent facts |
| LLM provider | Generate local model response | Must not bypass privacy boundary |
| Feature services | Onboarding and guided investigation orchestration | No autonomous source edits |
| CLI / Python API | User-facing entry points | Public command/API contract still to be finalized |

## 2.5 Language extensibility

Each language has its own Tree-sitter grammar and extraction logic. The core should not have a separate copy of every domain model for each language.

Recommended pattern:

- Language-specific parser/extractor modules understand grammar-specific node types.
- They emit shared normalized entities (for example, file, module, class, function, method, import, call site).
- Optional language-specific metadata can be retained in a typed extension field or a carefully bounded metadata structure.
- Shared graph, retrieval and feature layers consume the normalized contract.
- Add a new language by implementing and testing its adapter against the shared contract.

Do not force genuinely different language semantics into misleading generic fields. Extend the common model only when a concept is broadly meaningful; otherwise retain explicit language-specific metadata.

## 2.6 AST, graph and GraphRAG

- **AST:** hierarchical syntax structure produced by a parser for one source file.
- **Extraction:** transforms selected AST nodes into useful repository facts/entities.
- **Repository graph:** explicit entities and cross-entity relationships, often spanning files.
- **Graph retrieval:** traverses relevant relationships to gather connected context.
- **GraphRAG:** combines graph-derived context with retrieval and language-model generation.

Tree-sitter supplies syntax trees; it does not automatically create a repository graph or implement GraphRAG.

## 2.7 Storage and deployment

For the MVP, prefer a simple local index/graph implementation that can be replaced behind interfaces. NetworkX is a candidate for in-memory graph operations; persistence choice is not yet finalized. Do not add Neo4j, PostgreSQL, or a vector database until a concrete requirement justifies the operational cost.

The first user-facing experience is expected to be local. CLI and Python API are both desirable, but the exact public API and command contract remain to be confirmed.
