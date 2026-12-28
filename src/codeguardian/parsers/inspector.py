import argparse
from pathlib import Path

from tree_sitter import Node

from codeguardian.ingestion.repository_scanner import (
    RepositoryScanner,
)
from codeguardian.parsers.registry import ParserRegistry


def print_ast(
    node: Node,
    source: bytes,
    named_only: bool = True,
) -> None:
    stack = [(node, 0, None)]

    while stack:
        current, depth, field_name = stack.pop()

        indent = "    " * depth

        field = (
            f"{field_name}: "
            if field_name
            else ""
        )

        text = source[
            current.start_byte:current.end_byte
        ].decode("utf-8")

        preview = text.replace("\n", "\\n")

        if len(preview) > 60:
            preview = preview[:57] + "..."

        print(
            f"{indent}{field}{current.type}"
            f" [{current.start_point.row + 1}:"
            f"{current.start_point.column}]"
            f" {preview!r}"
        )

        children = []

        for index, child in enumerate(current.children):
            if named_only and not child.is_named:
                continue

            child_field = current.field_name_for_child(
                index
            )

            children.append(
                (child, depth + 1, child_field)
            )

        stack.extend(reversed(children))


def main():
    argument_parser = argparse.ArgumentParser(
        description="Inspect a source file syntax tree"
    )

    argument_parser.add_argument(
        "file",
        type=Path,
    )

    argument_parser.add_argument(
        "--all-nodes",
        action="store_true",
    )

    args = argument_parser.parse_args()

    language = RepositoryScanner.SUPPORTED_EXTENSIONS.get(
        args.file.suffix.lower()
    )

    if language is None:
        argument_parser.error(
            f"Unsupported file type: {args.file.suffix}"
        )

    source = args.file.read_bytes()

    registry = ParserRegistry()
    tree = registry.parse(source, language)

    print_ast(
        tree.root_node,
        source,
        named_only=not args.all_nodes,
    )


if __name__ == "__main__":
    main()