# 1. Product vision and requirements

## 1.1 Vision

CodeGuardian is a local-first repository intelligence tool that helps developers understand unfamiliar codebases and investigate bugs with traceable evidence.

It should combine deterministic code structure analysis with retrieval and local language-model reasoning. It is not intended to be merely a chat interface over source files, and it must not silently modify a user's code.

## 1.2 Target users

- Developers joining an unfamiliar repository.
- Developers investigating a bug or unexpected behaviour.
- Small engineering teams that need repository understanding without sending proprietary source code to hosted AI services.

## 1.3 MVP goals

The agreed MVP priorities are:

1. **Repository onboarding:** explain repository structure, important modules, key entities, and relationships, with file/line evidence where available.
2. **Guided bug investigation:** help trace a reported symptom through relevant code and dependencies; present hypotheses, supporting evidence, gaps, and suggested next checks.

The MVP is local-only for source processing and model inference. A working MVP is prioritized over advanced architecture.

## 1.4 Non-goals for the first MVP

- Autonomous code edits or automatic bug fixes.
- Hosted LLM calls or uploading source code to external AI services.
- Full enterprise multi-user service or hosted SaaS.
- Complete semantic understanding of every language/framework.
- Advanced multi-agent orchestration.
- Full-scale GraphRAG or a dedicated graph database before a demonstrated need.
- PR automation and deep GitHub integration.

## 1.5 Functional requirements

| ID | Requirement | MVP status |
|---|---|---|
| FR-01 | Scan a repository and discover supported source files | Partially implemented |
| FR-02 | Parse Java and Python source with Tree-sitter | Partially implemented |
| FR-03 | Extract language-specific syntax into shared normalized entities | Partially implemented |
| FR-04 | Preserve source locations for traceable evidence | In progress; verify coverage |
| FR-05 | Build relationships between repository entities | Planned |
| FR-06 | Answer repository onboarding questions using retrieved context | Planned |
| FR-07 | Guide bug investigation using evidence and uncertainty | Planned |
| FR-08 | Run local model inference without sending source code to a hosted model | Planned |
| FR-09 | Expose core functionality through a Python API | Planned; public interface undecided |
| FR-10 | Provide a pip-installable package and usable CLI | Packaging scaffold exists; user workflow not complete |

## 1.6 Quality requirements

- **Privacy:** source code and prompts containing source context remain on the user's machine in the MVP.
- **Grounding:** responses should cite repository paths and line ranges when possible.
- **Honesty:** distinguish observed facts, inferred hypotheses, and unknowns.
- **Resilience:** parsing errors in one file should not prevent indexing the entire repository.
- **Maintainability:** language-specific parsing should be isolated behind shared interfaces.
- **Testability:** deterministic parsing, normalization, graph and retrieval logic should be tested independently of LLM output.
- **Extensibility:** new language support should primarily require a parser/extractor adapter, not a rewrite of core services.

## 1.7 MVP success criteria

A user should be able to point CodeGuardian at a supported repository, build an index locally, ask an onboarding question, and investigate a concrete issue. Answers should identify relevant files and explain why the evidence matters. A clean environment should be able to install the package and run the documented workflow.

The exact command names, supported repository size, model/hardware baseline, and quality thresholds remain to be validated before release.
