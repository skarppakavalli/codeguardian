from collections.abc import Iterator

from tree_sitter import Node

from codeguardian.models.common import (
    ParseError,
    SourceLocation,
)

# Given a Tree-sitter node and the original source bytes, retrieve the text represented by that node
def get_node_text(
    node: Node | None,
    source: bytes,
) -> str | None:
    if node is None:
        return None

    return source[
        node.start_byte:node.end_byte
    ].decode("utf-8")

# provides relevant line numbers and column numbers for especially for our "SourceLocation" Model class
def get_source_location(
    node: Node,
) -> SourceLocation:
    return SourceLocation(
        start_line=node.start_point.row + 1, # tree-sitter: uses 0 as row starting (i.e:- 1st line => 0th row) so, FOR READABILITY we are adding +1
        end_line=node.end_point.row + 1, # same reason as above
        start_column=node.start_point.column, # Col also starts with 0, but for easier compatibility with Tree-sitter and source processing we are keeping it as 0 itself
        end_column=node.end_point.column, # same reason as above
    )

# provides the src code of the given "node" and it's particular "field_name" (like, "name", "parameters", "return_type", "body")
# Why separate get_field_text() and get_node_text()?
#   Sometimes we already have the required node. Other times we need to find it using a field name.
def get_field_text(
    node: Node,
    field_name: str,
    source: bytes,
) -> str | None:
    child = node.child_by_field_name(field_name)

    return get_node_text(child, source) # calls our other utility function in this file

# Visits every node within a given subtree, including the starting node
# Why iteration instead of recursion?
#   Python has a recursion depth limit. Deeply nested source code could potentially exceed it
def walk_nodes(
    node: Node,
    named_only: bool = True,
) -> Iterator[Node]:
    # Python lists can be used as stacks
    stack = [node] # Initially, the stack contains only the starting node.

    while stack: # Continue until the stack becomes empty
        current = stack.pop()

        yield current # Return the current node to the caller and "temporarily pause execution"

        children = (
            current.named_children
            if named_only
            else current.children
        )

        stack.extend(reversed(children)) # Add the children to the stack in reverse order (because, we want to travel Left - to - Right DFS)

# "yields" only nodes matching the "requested type"
def find_nodes(
    node: Node,
    node_type: str,
) -> Iterator[Node]:
    for current in walk_nodes(node): # uses "walk_nodes(node)" and traverses full tree but "yields" only the nodes which are of the req type
        if current.type == node_type: # "yields" only nodes matching the "requested type"
            yield current

# NOTE: tree-sitter primarily detects syntax problems it can miss problems occurring during execution
def collect_parse_errors(
    root: Node,
) -> list[ParseError]:
    errors: list[ParseError] = [] # error list

    if not root.has_error: # True if, this node or its descendants contain a syntax error so, if it is False, it means the whole tree has no error
        return errors

    for node in walk_nodes(root, named_only=False): # Why "named_only=False"? Because missing syntax elements can include anonymous nodes (like, : ;) and If we only traverse named nodes, we could miss some of these errors
        if node.is_error: # This node itself represents unexpected(error) syntax
            errors.append(
                ParseError(
                    message="Unexpected syntax",
                    node_type=node.type,
                    location=get_source_location(node),
                )
            )

        elif node.is_missing: # This node represents a missing syntax element (like, ; must be there but it is missed)
            errors.append(
                ParseError(
                    message=f"Missing {node.type}",
                    node_type=node.type,
                    location=get_source_location(node),
                )
            )

    return errors