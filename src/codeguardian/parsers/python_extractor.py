"""Tree-sitter based extraction of the existing Python syntax models."""
from tree_sitter import Node

from codeguardian.models.common import CallSite, ImportInfo, Language, Parameter
from codeguardian.models.python import (
    PythonClass,
    PythonDecorator,
    PythonFunction,
    PythonSourceFile,
)
from codeguardian.models.repository import SourceFile
from codeguardian.parsers.ast_utils import (
    collect_parse_errors,
    get_node_text,
    get_source_location,
)
from codeguardian.parsers.registry import ParserRegistry


class PythonExtractor:
    def extract(self, source_file: SourceFile, source: bytes) -> PythonSourceFile:
        tree = ParserRegistry.parse(source, Language.PYTHON)
        root = tree.root_node
        module_name = self._module_name(source_file.relative_path)
        data = source_file.model_dump()
        data.update(
            language=Language.PYTHON,
            parse_errors=collect_parse_errors(root),
        )
        return PythonSourceFile(
            **data,
            module_name=module_name,
            documentation=self._docstring(root, source),
            imports=self._extract_imports(root, source),
            classes=self._extract_classes(root, source, module_name),
            functions=self._extract_functions(root, source, module_name),
            attributes=self._extract_scope_attributes(root, source, "module"),
        )

    @staticmethod
    def _module_name(relative_path: str) -> str:
        path = relative_path.replace("\\", "/")
        if path.endswith("/__init__.py"):
            path = path[:-len("/__init__.py")]
        elif path == "__init__.py":
            return ""
        else:
            path = path[:-3] if path.endswith(".py") else path
        return path.replace("/", ".")

    def _extract_imports(self, root: Node, source: bytes) -> list[ImportInfo]:
        result = []
        for node in root.named_children:
            if node.type == "import_statement":
                for item in node.named_children:
                    if item.type == "aliased_import":
                        module = self._field_text(item, "name", source)
                        alias = self._field_text(item, "alias", source)
                    else:
                        module, alias = get_node_text(item, source), None
                    if module:
                        result.append(ImportInfo(module=module, alias=alias,
                                                 location=get_source_location(node)))
            elif node.type == "import_from_statement":
                module_node = node.child_by_field_name("module_name")
                raw_module = get_node_text(module_node, source) or ""
                prefix = next((c for c in module_node.named_children
                               if c.type == "import_prefix"), None) if module_node else None
                prefix_text = get_node_text(prefix, source) or ""
                level = len(prefix_text)
                module = raw_module[level:] if level else raw_module
                for item in node.named_children:
                    if (
                        module_node is not None
                        and item.start_byte == module_node.start_byte
                        and item.end_byte == module_node.end_byte
                    ) or item.type == "import_prefix":
                        continue
                    if item.type == "wildcard_import":
                        result.append(ImportInfo(
                            module=module,
                            is_wildcard=True,
                            relative_level=level,
                            location=get_source_location(node),
                        ))
                    elif item.type in {"aliased_import", "dotted_name", "identifier"}:
                        name = self._field_text(item, "name", source) or get_node_text(item, source)
                        alias = self._field_text(item, "alias", source)
                        result.append(ImportInfo(module=module, name=name, alias=alias,
                                                 relative_level=level,
                                                 location=get_source_location(node)))
        return result

    def _extract_classes(self, root: Node, source: bytes, scope: str) -> list[PythonClass]:
        classes = []
        for child in root.named_children:
            definition = self._definition_node(child)
            if definition is not None and definition.type == "class_definition":
                classes.append(self._extract_class(definition, source, scope))
        return classes

    def _extract_class(self, node: Node, source: bytes, parent_scope: str) -> PythonClass:
        body = node.child_by_field_name("body")
        name = self._required_field_text(node, "name", source, "class")
        qualified_name = self._qualified_name(parent_scope, name)
        return PythonClass(
            name=name,
            qualified_name=qualified_name,
            base_classes=self._arguments(node.child_by_field_name("superclasses"), source),
            decorators=self._decorators(node, source),
            methods=self._extract_methods(body, source, qualified_name),
            nested_classes=self._extract_nested_classes(body, source, qualified_name),
            attributes=self._extract_scope_attributes(body, source, "class"),
            documentation=self._docstring(body, source) if body else None,
            location=get_source_location(node),
        )

    def _extract_functions(self, root: Node, source: bytes, scope: str) -> list[PythonFunction]:
        functions = []
        for child in root.named_children:
            definition = self._definition_node(child)
            if definition is not None and definition.type == "function_definition":
                functions.append(self._extract_function(definition, source, scope))
        return functions

    def _extract_methods(self, body: Node | None, source: bytes, scope: str) -> list[PythonFunction]:
        methods = []
        for child in body.named_children if body else []:
            definition = self._definition_node(child)
            if definition is not None and definition.type == "function_definition":
                methods.append(self._extract_function(definition, source, scope))
        return methods

    def _extract_nested_classes(
        self, body: Node | None, source: bytes, scope: str
    ) -> list[PythonClass]:
        classes = []
        for child in body.named_children if body else []:
            definition = self._definition_node(child)
            if definition is not None and definition.type == "class_definition":
                classes.append(self._extract_class(definition, source, scope))
        return classes

    def _extract_function(self, node: Node, source: bytes, parent_scope: str) -> PythonFunction:
        body = node.child_by_field_name("body")
        name = self._required_field_text(node, "name", source, "function")
        qualified_name = self._qualified_name(parent_scope, name)
        return PythonFunction(
            name=name,
            qualified_name=qualified_name,
            is_async=any(c.type == "async" for c in node.children),
            parameters=self._parameters(node.child_by_field_name("parameters"), source),
            return_type=self._field_text(node, "return_type", source),
            decorators=self._decorators(node, source),
            calls=self._extract_calls(body, source),
            attributes=self._extract_instance_attributes(body, source),
            nested_functions=self._extract_nested_functions(body, source, qualified_name),
            nested_classes=self._extract_nested_classes(body, source, qualified_name),
            documentation=self._docstring(body, source) if body else None,
            location=get_source_location(node),
            body_location=get_source_location(body) if body else None,
        )

    def _extract_nested_functions(
        self, body: Node | None, source: bytes, scope: str
    ) -> list[PythonFunction]:
        functions = []
        for child in body.named_children if body else []:
            definition = self._definition_node(child)
            if definition is not None and definition.type == "function_definition":
                functions.append(self._extract_function(definition, source, scope))
        return functions

    def _extract_calls(self, body: Node | None, source: bytes) -> list[CallSite]:
        calls = []

        def visit(node: Node) -> None:
            if node.type in {
                "function_definition", "class_definition", "decorated_definition"
            }:
                return
            if node.type == "call":
                calls.append(self._make_call_site(node, source))
            for child in node.named_children:
                visit(child)

        if body is not None:
            visit(body)
        return calls

    def _make_call_site(self, node: Node, source: bytes) -> CallSite:
        function = node.child_by_field_name("function")
        name = None
        receiver = None
        if function is not None:
            if function.type == "attribute":
                name = self._field_text(function, "attribute", source)
                receiver = self._field_text(function, "object", source)
            elif function.type == "identifier":
                name = get_node_text(function, source)
        arguments = node.child_by_field_name("arguments")
        return CallSite(
            name=name,
            receiver=receiver,
            arguments=(
                [get_node_text(argument, source) or ""
                 for argument in arguments.named_children]
                if arguments is not None else []
            ),
            expression=get_node_text(node, source) or "",
            location=get_source_location(node),
        )

    @staticmethod
    def _qualified_name(parent_scope: str, name: str) -> str:
        return f"{parent_scope}.{name}" if parent_scope else name

    def _extract_scope_attributes(
        self, scope: Node | None, source: bytes, kind: str
    ) -> list:
        attributes = []
        for statement in scope.named_children if scope else []:
            if statement.type in {"function_definition", "class_definition", "decorated_definition"}:
                continue
            assignment = self._assignment_node(statement)
            if assignment is not None:
                for target in self._assignment_targets(assignment):
                    if target.type == "identifier":
                        attributes.append(self._make_attribute(
                            target, assignment, source, kind
                        ))
        return attributes

    def _extract_instance_attributes(
        self, body: Node | None, source: bytes
    ) -> list:
        attributes = []

        def visit(scope: Node) -> None:
            for statement in scope.named_children:
                if statement.type in {
                    "function_definition", "class_definition", "decorated_definition"
                }:
                    continue
                assignment = self._assignment_node(statement)
                if assignment is not None:
                    for target in self._assignment_targets(assignment):
                        if target.type == "attribute":
                            attributes.append(self._make_attribute(
                                target, assignment, source, "instance"
                            ))
                for child in statement.named_children:
                    if child.type == "block":
                        visit(child)

        if body is not None:
            visit(body)
        return attributes

    @staticmethod
    def _assignment_node(statement: Node) -> Node | None:
        if statement.type in {"assignment", "annotated_assignment"}:
            return statement
        if statement.type == "expression_statement" and statement.named_children:
            child = statement.named_children[0]
            if child.type in {"assignment", "annotated_assignment"}:
                return child
        return None

    @staticmethod
    def _assignment_targets(node: Node) -> list[Node]:
        targets = [node.child_by_field_name("left")]
        right = node.child_by_field_name("right")
        if right is not None and right.type == "assignment":
            targets.extend(PythonExtractor._assignment_targets(right))
        return [target for target in targets if target is not None]

    def _make_attribute(
        self, target: Node, assignment: Node, source: bytes, kind: str
    ):
        if target.type == "attribute":
            name = self._field_text(target, "attribute", source)
            receiver = self._field_text(target, "object", source)
        else:
            name = get_node_text(target, source)
            receiver = None
        if name is None:
            raise ValueError(
                f"Could not extract attribute name at "
                f"{get_source_location(target)}"
            )
        from codeguardian.models.python import PythonAttribute, PythonAttributeKind
        return PythonAttribute(
            name=name,
            kind=PythonAttributeKind(kind),
            receiver=receiver,
            type_annotation=self._field_text(assignment, "type", source),
            initial_value=self._assignment_value(assignment, target, source),
            location=get_source_location(target),
        )

    @classmethod
    def _assignment_value(
        cls, assignment: Node, target: Node, source: bytes
    ) -> str | None:
        left = assignment.child_by_field_name("left")
        if left is not None and left.start_byte == target.start_byte \
                and left.end_byte == target.end_byte:
            return get_node_text(assignment.child_by_field_name("right"), source)
        right = assignment.child_by_field_name("right")
        if right is not None and right.type == "assignment":
            return cls._assignment_value(right, target, source)
        return get_node_text(right, source)

    def _parameters(self, node: Node | None, source: bytes) -> list[Parameter]:
        if node is None:
            return []
        has_positional_separator = any(
            child.type == "positional_separator"
            for child in node.named_children
        )
        result, kind = [], (
            "positional_only" if has_positional_separator
            else "positional_or_keyword"
        )
        for child in node.named_children:
            if child.type == "positional_separator":
                kind = "positional_or_keyword"
                continue
            if child.type == "keyword_separator":
                kind = "keyword_only"
                continue
            parameter = self._parameter(child, source, kind)
            if parameter:
                result.append(parameter)
                if self._contains_type(child, "list_splat_pattern"):
                    kind = "keyword_only"
        return result

    def _parameter(self, node: Node, source: bytes, kind: str) -> Parameter | None:
        name_node = node.child_by_field_name("name")
        if name_node is None and node.type == "identifier":
            name_node = node
        if name_node is None:
            name_node = next(
                (child for child in node.named_children
                 if child.type == "identifier"),
                None,
            )
        splat_type = None
        if name_node is None:
            splat = next((child for child in node.named_children
                          if child.type in {"list_splat_pattern", "dictionary_splat_pattern"}), None)
            if splat is not None:
                splat_type = splat.type
                name_node = splat.named_children[-1] if splat.named_children else None
        if name_node is None and node.type in {"list_splat_pattern", "dictionary_splat_pattern"}:
            name_node = node.named_children[-1] if node.named_children else None
        name = get_node_text(name_node, source)
        if not name:
            return None
        if node.type == "list_splat_pattern" or splat_type == "list_splat_pattern":
            name, kind = "*" + name, "var_positional"
        elif node.type == "dictionary_splat_pattern" or splat_type == "dictionary_splat_pattern":
            name, kind = "**" + name, "var_keyword"
        return Parameter(name=name,
                         type_annotation=self._field_text(node, "type", source),
                         default_value=self._field_text(node, "value", source),
                         kind=kind, location=get_source_location(node))

    def _decorators(self, node: Node, source: bytes) -> list[PythonDecorator]:
        wrapper = node.parent
        if wrapper is None or wrapper.type != "decorated_definition":
            return []
        result = []
        for decorator in wrapper.named_children:
            if decorator.type != "decorator":
                continue
            value = decorator.named_children[0] if decorator.named_children else None
            if value and value.type == "call":
                name = self._field_text(value, "function", source) or ""
                args = self._arguments(value.child_by_field_name("arguments"), source)
            else:
                name, args = get_node_text(value, source) or "", []
            result.append(PythonDecorator(name=name, arguments=args,
                                          location=get_source_location(decorator)))
        return result

    @staticmethod
    def _definition_node(node: Node | None) -> Node | None:
        if node and node.type == "decorated_definition":
            return node.named_children[-1] if node.named_children else None
        return node

    @staticmethod
    def _field_text(node: Node, field: str, source: bytes) -> str | None:
        return get_node_text(node.child_by_field_name(field), source)

    @classmethod
    def _required_field_text(
        cls, node: Node, field: str, source: bytes, declaration: str
    ) -> str:
        value = cls._field_text(node, field, source)
        if value is None:
            raise ValueError(
                f"Could not extract {declaration} name at "
                f"{get_source_location(node)}"
            )
        return value

    @staticmethod
    def _contains_type(node: Node, node_type: str) -> bool:
        return any(child.type == node_type for child in node.named_children)

    @staticmethod
    def _arguments(node: Node | None, source: bytes) -> list[str]:
        return [get_node_text(c, source) or "" for c in node.named_children] if node else []

    @staticmethod
    def _docstring(node: Node | None, source: bytes) -> str | None:
        if node is None:
            return None
        first = next(
            (child for child in node.named_children if child.type != "comment"),
            None,
        )
        if first and first.type == "expression_statement" and first.named_children:
            string = first.named_children[0]
            if string.type == "string":
                return get_node_text(string, source)
        return None
