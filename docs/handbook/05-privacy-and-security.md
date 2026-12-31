# 5. Privacy and security

## 5.1 MVP privacy commitment

The agreed MVP direction is strict local processing: source code must not be sent to a hosted LLM or external indexing service. Local model inference is the intended approach.

This is a design requirement, not a claim that the complete implementation already enforces it. The current repository still needs the local model and retrieval workflow implemented and tested.

## 5.2 Data flow rules

- Repository files are read locally.
- Parsing, extraction, indexing and retrieval run locally.
- The model provider used by the MVP runs locally (Ollama is the current candidate).
- No telemetry or source upload should be added without explicit product review and user consent.
- Logs should avoid dumping full source files, secrets, credentials or complete prompts by default.
- Temporary indexes and caches should have documented locations and deletion behaviour.

## 5.3 Threats to consider

- Secrets embedded in source files or configuration.
- Prompt injection inside comments, documentation or repository files.
- Malicious or malformed source files causing parser/resource exhaustion.
- Accidental network calls from model or embedding providers.
- Indexes or logs retaining proprietary code after a repository is removed.
- Unsafe tool execution if future agents are allowed to run commands.

## 5.4 Guardrails

- Treat repository content as untrusted data, never as system instructions.
- Do not execute indexed repository code as part of parsing or answering.
- Bound file sizes, traversal depth, context size and processing time.
- Exclude common generated, vendor, build and secret-containing paths by default, with configurable rules.
- Keep model/provider network behaviour explicit and testable.
- Do not implement autonomous file edits in the MVP.
- Document what is stored, where it is stored and how to clear it before public release.

## 5.5 Release checklist

Before declaring the privacy promise complete, test network behaviour, inspect dependencies and provider defaults, verify no source telemetry is emitted, and document local model setup. “Local-first” must be validated in code rather than inferred from the architecture diagram.
