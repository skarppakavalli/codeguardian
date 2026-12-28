import tree_sitter_java
import tree_sitter_python

from tree_sitter import (
    Language as TreeSitterLanguage,
    Parser,
    Tree,
)

from codeguardian.models.common import Language


class ParserRegistry:

    _languages = {
        Language.JAVA: TreeSitterLanguage(
            tree_sitter_java.language()
        ),
        Language.PYTHON: TreeSitterLanguage(
            tree_sitter_python.language()
        ),
    }

    @classmethod
    def get_parser(cls, language: Language) -> Parser:

        grammar = cls._languages.get(language)

        if grammar is None:
            raise ValueError(
                f"Unsupported language: {language}"
            )

        return Parser(grammar)

    @classmethod
    def parse(
        cls,
        source: bytes,
        language: Language,
    ) -> Tree:

        parser = cls.get_parser(language)

        return parser.parse(source)