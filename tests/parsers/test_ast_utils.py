from codeguardian.models.common import Language

from codeguardian.parsers.ast_utils import (
    collect_parse_errors,
    find_nodes,
    get_field_text,
    get_node_text,
    get_source_location,
    walk_nodes,
)

from codeguardian.parsers.registry import ParserRegistry


def test_get_node_text():
    source = b"def calculate():\n    pass"

    tree = ParserRegistry().parse(
        source,
        Language.PYTHON,
    )

    function = next(
        find_nodes(
            tree.root_node,
            "function_definition",
        )
    )

    name = function.child_by_field_name("name")

    assert get_node_text(name, source) == "calculate"


def test_get_field_text():
    source = b"public class Owner {}"

    tree = ParserRegistry().parse(
        source,
        Language.JAVA,
    )

    java_class = next(
        find_nodes(
            tree.root_node,
            "class_declaration",
        )
    )

    assert get_field_text(
        java_class,
        "name",
        source,
    ) == "Owner"


def test_source_location():
    source = b"\ndef calculate():\n    pass"

    tree = ParserRegistry().parse(
        source,
        Language.PYTHON,
    )

    function = next(
        find_nodes(
            tree.root_node,
            "function_definition",
        )
    )

    location = get_source_location(function)

    assert location.start_line == 2
    assert location.end_line == 3
    assert location.start_column == 0


def test_unicode_source_text():
    source = 'name = "தமிழ்"'.encode("utf-8")

    tree = ParserRegistry().parse(
        source,
        Language.PYTHON,
    )

    string_node = next(
        find_nodes(tree.root_node, "string")
    )

    assert get_node_text(
        string_node,
        source,
    ) == '"தமிழ்"'


def test_walk_nodes():
    source = b"x = 10"

    tree = ParserRegistry().parse(
        source,
        Language.PYTHON,
    )

    nodes = list(walk_nodes(tree.root_node))

    assert nodes[0].type == "module"
    assert any(
        node.type == "assignment"
        for node in nodes
    )


def test_find_multiple_functions():
    source = (
        b"def first():\n    pass\n\n"
        b"def second():\n    pass"
    )

    tree = ParserRegistry().parse(
        source,
        Language.PYTHON,
    )

    functions = list(
        find_nodes(
            tree.root_node,
            "function_definition",
        )
    )

    assert len(functions) == 2


def test_collect_parse_errors():
    tree = ParserRegistry().parse(
        b"def broken(",
        Language.PYTHON,
    )

    errors = collect_parse_errors(tree.root_node)

    assert len(errors) > 0
    assert errors[0].location is not None


def test_no_parse_errors():
    tree = ParserRegistry().parse(
        b"x = 1",
        Language.PYTHON,
    )

    assert collect_parse_errors(tree.root_node) == []