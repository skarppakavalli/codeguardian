import pytest

from codeguardian.models.common import Language
from codeguardian.parsers.registry import ParserRegistry


def test_java_parser():
    registry = ParserRegistry()

    tree = registry.parse(
        b"public class Owner {}",
        Language.JAVA,
    )

    assert tree.root_node.type == "program"
    assert not tree.root_node.has_error


def test_python_parser():
    registry = ParserRegistry()

    tree = registry.parse(
        b"def add(a, b):\n    return a + b",
        Language.PYTHON,
    )

    assert tree.root_node.type == "module"
    assert not tree.root_node.has_error


def test_invalid_python_source():
    registry = ParserRegistry()

    tree = registry.parse(
        b"def broken(",
        Language.PYTHON,
    )

    assert tree.root_node.has_error


def test_unsupported_language():
    registry = ParserRegistry()

    with pytest.raises(ValueError):
        registry.get_parser("javascript")