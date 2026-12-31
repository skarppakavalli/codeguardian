# 3. Technology decisions

This page records the current technology direction. An ADR captures the reasoning and consequences of a significant decision.

## 3.1 Current stack

| Area | Current / proposed technology | Status |
|---|---|---|
| Language | Python >=3.12 | Present in project metadata |
| Package/build | `uv`, `uv_build`, `pyproject.toml` | Present in project metadata |
| Data contracts | Pydantic v2 | Present in dependencies and models |
| Parsing | Tree-sitter | Present |
| Java grammar | `tree-sitter-java` | Present |
| Python grammar | `tree-sitter-python` | Present |
| Tests | pytest | Present in dev dependencies and tests |
| Graph | NetworkX candidate | Planned / not yet locked |
| Local model runtime | Ollama candidate | Planned |
| Local model | Select after hardware and quality evaluation | Undecided |
| Semantic retrieval | Start simple; embeddings/vector store only if evaluation supports it | Undecided |
| CLI | Existing console-script declaration; end-user workflow needs validation | Partial |
| Distribution | PyPI-compatible wheel/sdist | Planned |

## 3.2 Decision principles

- Prefer the smallest dependency set that meets a demonstrated need.
- Keep external services optional and outside core parsing.
- Evaluate model quality, speed, memory requirements, and license before selecting a default model.
- Use abstractions where they protect a real boundary (language adapters, model provider), not as speculative layers.
- Avoid premature infrastructure.

## 3.3 ADR index

- [ADR-001: Python package and modular architecture](decisions/ADR-001-package-architecture.md)
- [ADR-002: Tree-sitter for source parsing](decisions/ADR-002-tree-sitter.md)
- [ADR-003: Local-only LLM for MVP](decisions/ADR-003-local-llm.md)
- [ADR-004: Shared normalized code model](decisions/ADR-004-normalized-models.md)
- [ADR-005: Start with a lightweight repository graph](decisions/ADR-005-repository-graph.md)

## 3.4 How to add an ADR

Create the next numbered file in `docs/handbook/decisions/` with:

- **Status:** proposed, accepted, superseded, or rejected.
- **Context:** the problem and constraints.
- **Decision:** what we chose.
- **Alternatives:** realistic options considered.
- **Consequences:** benefits, costs, risks and follow-up work.
- **Review trigger:** what new evidence would justify revisiting it.
