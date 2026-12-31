# ADR-002: Tree-sitter for source parsing

- **Status:** Accepted
- **Decision:** Use Tree-sitter grammars to parse supported source languages.
- **Context:** Regex-based parsing is too fragile for nested syntax, comments, strings, and language constructs. Tree-sitter provides syntax trees and error-tolerant parsing.
- **Consequences:** Each language needs a grammar and extractor. Tree-sitter handles syntax parsing; CodeGuardian remains responsible for semantic normalization and relationship extraction.
