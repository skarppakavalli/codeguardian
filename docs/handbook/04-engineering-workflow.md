# 4. Engineering workflow and collaboration

## 4.1 Shared source of truth

Both contributors work from the same GitHub repository. Code, tests, issues, pull requests, handbook pages and editable diagrams belong there. Do not let key decisions live only in private chat history.

## 4.2 Branch and pull-request workflow

1. Keep `main` in a working state.
2. Create a focused branch, for example `feat/python-extractor` or `fix/parser-error-recovery`.
3. Keep each PR scoped to one coherent change.
4. Add or update pytest tests with the implementation.
5. Run the relevant test suite and formatting/lint checks adopted by the project.
6. Open a PR with purpose, design notes, tests run, known limitations and documentation/diagram updates.
7. Have the other contributor review before merging.
8. Delete merged branches.

Avoid pushing unfinished work directly to `main`. Coordinate before changing shared interfaces or model contracts.

## 4.3 Parallel work

Parallelize by component only after agreeing on the interface. For example, one contributor may work on ingestion/parser extraction while the other prototypes local model/retrieval interfaces. Before integrating, agree on entity IDs, source spans, relationship types, error handling and serialization.

Do not let two branches independently redefine the same Pydantic model. Changes to shared contracts should be discussed and reviewed together.

## 4.4 Definition of done for a batch

A batch is complete only when:

- The intended behaviour is implemented.
- Unit/integration tests cover important success and failure paths.
- Existing tests still pass.
- Errors and unsupported cases are explicit.
- Public interfaces and configuration are documented.
- The relevant draw.io diagram reflects the actual implementation.
- Handbook status labels are updated.
- A reviewer can understand the change from the PR.

## 4.5 Testing strategy

- Unit-test file filtering, language detection, parser helpers, extraction, normalization and relationship creation.
- Use small source fixtures for parser tests, including comments and strings that resemble code to prevent regex-style false positives.
- Test malformed and partially valid files.
- Test that source locations remain correct.
- Add integration tests over small representative Java and Python repositories.
- Keep core tests deterministic and independent of Ollama.
- Test local LLM integration separately; allow it to be skipped when the runtime/model is unavailable.
- Add end-to-end tests for install, index, onboarding and investigation before release.

Prefer pytest automation. Manual checks should be reserved for workflows that cannot reasonably be automated.

## 4.6 Diagrams and design reviews

Use diagrams.net (draw.io) as the primary diagramming tool. Commit editable `.drawio` XML files. PNG/SVG exports may be added when useful, but must not replace editable sources.

Before each implementation batch, review the relevant architecture/flow and interfaces. After the batch, update the diagram to show what was actually built and label remaining planned components.

## 4.7 Suggested repository organization

Add documentation progressively; do not create empty folders merely to match a template.

```text
docs/
  handbook/
    README.md
    01-product-and-requirements.md
    02-architecture.md
    03-technology-decisions.md
    04-engineering-workflow.md
    05-privacy-and-security.md
    06-roadmap.md
    decisions/
  diagrams/
    README.md
    *.drawio
```
