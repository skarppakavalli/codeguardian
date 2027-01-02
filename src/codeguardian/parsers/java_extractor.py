"""
Receives the existing SourceFile metadata and the original source bytes.
It parses the source, converts syntax nodes into our Pydantic models, and returns a JavaSourceFile.
"""
from tree_sitter import Node

from codeguardian.models.common import (
    CallSite,
    ImportInfo,
    Language,
)
from codeguardian.models.java import (
    JavaAccessModifier,
    JavaAnnotation,
    JavaAttribute,
    JavaClass,
    JavaMethod,
    JavaMethodKind,
    JavaParameter,
    JavaSourceFile,
    JavaTypeKind,
    JavaModifier,
)
from codeguardian.models.repository import SourceFile
from codeguardian.parsers.ast_utils import (
    get_node_text,
    get_source_location,
)
from codeguardian.parsers.registry import ParserRegistry


ACCESS_MODIFIERS = {
    "public": JavaAccessModifier.PUBLIC,
    "protected": JavaAccessModifier.PROTECTED,
    "private": JavaAccessModifier.PRIVATE,
}

MODIFIERS = {
    modifier.value: modifier
    for modifier in JavaModifier
}

CLASS_KINDS = {
    "class_declaration": JavaTypeKind.CLASS,
    "interface_declaration": JavaTypeKind.INTERFACE,
    "enum_declaration": JavaTypeKind.ENUM,
    "record_declaration": JavaTypeKind.RECORD,
    "annotation_type_declaration": JavaTypeKind.ANNOTATION,
}


class JavaExtractor:

    def extract(
        self,
        source_file: SourceFile,
        source: bytes,
    ) -> JavaSourceFile:

        tree = ParserRegistry.parse(source, Language.JAVA)
        root = tree.root_node

        package_name = self._extract_package(root, source)
        imports = self._extract_imports(root, source)
        classes = self._extract_classes(root, source)

        data = source_file.model_dump()
        data.update({
            "language": Language.JAVA,
            "parse_errors": self._extract_parse_errors(root),
        })

        return JavaSourceFile(
            **data,
            package_name=package_name,
            imports=imports,
            classes=classes,
        )

    def _extract_package(
        self,
        root: Node,
        source: bytes,
    ) -> str | None:

        for node in root.named_children:
            if node.type == "package_declaration":
                for child in node.named_children:
                    if child.type in {
                        "identifier",
                        "scoped_identifier",
                    }:
                        return get_node_text(child, source)

        return None

    def _extract_imports(
        self,
        root: Node,
        source: bytes,
    ) -> list[ImportInfo]:

        imports = []

        for node in root.named_children:
            if node.type != "import_declaration":
                continue

            path_node = next(
                (
                    child
                    for child in node.named_children
                    if child.type in {
                        "identifier",
                        "scoped_identifier",
                    }
                ),
                None,
            )

            if path_node is None:
                continue

            imports.append(
                ImportInfo(
                    module=get_node_text(path_node, source),
                    is_static=any(
                        child.type == "static"
                        for child in node.children
                    ),
                    is_wildcard=any(
                        child.type == "asterisk"
                        for child in node.children
                    ),
                    location=get_source_location(node),
                )
            )

        return imports

    def _extract_classes(
        self,
        root: Node,
        source: bytes,
    ) -> list[JavaClass]:

        classes = []

        for node in root.named_children:
            if node.type in CLASS_KINDS:
                classes.append(
                    self._extract_class(node, source)
                )

        return classes

    def _extract_class(
        self,
        node: Node,
        source: bytes,
    ) -> JavaClass:

        name = self._field_text(node, "name", source)

        if name is None:
            raise ValueError(
                f"Could not extract class name at "
                f"{get_source_location(node)}"
            )

        modifiers = self._extract_modifiers(node)
        annotations = self._extract_annotations(node, source)
        body = self._find_body(node)

        attributes = []
        methods = []
        nested_classes = []

        if body is not None:
            for child in body.named_children:

                if child.type == "field_declaration":
                    attributes.extend(
                        self._extract_attributes(child, source)
                    )

                elif child.type in {
                    "method_declaration",
                    "constructor_declaration",
                }:
                    methods.append(
                        self._extract_method(child, source)
                    )
                elif child.type in CLASS_KINDS:
                    nested_classes.append(
                        self._extract_class(child, source)
                    )

        return JavaClass(
            name=name,
            kind=CLASS_KINDS[node.type],
            access_modifier=self._extract_access_modifier(node),
            modifiers=modifiers,
            annotations=annotations,
            type_parameters=self._extract_type_parameters(node, source),
            extends=self._extract_extends(node, source),
            implements=self._extract_implements(node, source),
            attributes=attributes,
            methods=methods,
            nested_classes=nested_classes,
            location=get_source_location(node),
        )

    def _extract_extends(self, node: Node, source: bytes) -> list[str]:
        if node.type == "interface_declaration":
            container = next(
                (child for child in node.named_children
                 if child.type == "extends_interfaces"),
                None,
            )
        else:
            container = node.child_by_field_name("superclass")
        if container is None:
            return []
        candidates = self._type_expressions(container)
        return [get_node_text(child, source) or "" for child in candidates]

    def _extract_implements(self, node: Node, source: bytes) -> list[str]:
        container = node.child_by_field_name("interfaces")
        if container is None:
            return []
        return [get_node_text(child, source) or ""
                for child in self._type_expressions(container)]

    @staticmethod
    def _type_expressions(container: Node) -> list[Node]:
        if len(container.named_children) == 1 \
                and container.named_children[0].type == "type_list":
            return list(container.named_children[0].named_children)
        return list(container.named_children)

    def _extract_attributes(
        self,
        node: Node,
        source: bytes,
    ) -> list[JavaAttribute]:

        type_annotation = self._field_text(
            node, "type", source
        )

        if type_annotation is None:
            return []

        modifiers = self._extract_modifiers(node)
        annotations = self._extract_annotations(node, source)
        attributes = []

        for child in node.named_children:
            if child.type != "variable_declarator":
                continue

            name = self._field_text(child, "name", source)

            if name is None:
                continue

            attributes.append(
                JavaAttribute(
                    name=name,
                    type_annotation=type_annotation,
                    access_modifier=self._extract_access_modifier(
                        node
                    ),
                    modifiers=modifiers,
                    annotations=self._extract_annotations(node, source),
                    initial_value=self._field_text(
                        child, "value", source
                    ),
                    location=get_source_location(child),
                )
            )

        return attributes

    def _extract_method(
        self,
        node: Node,
        source: bytes,
    ) -> JavaMethod:

        is_constructor = (
            node.type == "constructor_declaration"
        )

        name = self._field_text(node, "name", source)

        if name is None:
            raise ValueError(
                f"Could not extract method name at "
                f"{get_source_location(node)}"
            )

        modifiers = self._extract_modifiers(node)
        annotations = self._extract_annotations(node, source)

        parameters = []
        parameters_node = node.child_by_field_name(
            "parameters"
        )

        if parameters_node is not None:
            for child in parameters_node.named_children:
                if child.type in {
                    "formal_parameter",
                    "spread_parameter",
                }:
                    parameter = self._extract_parameter(
                        child, source
                    )
                    if parameter is not None:
                        parameters.append(parameter)

        body = node.child_by_field_name("body")

        return JavaMethod(
            name=name,
            kind=(
                JavaMethodKind.CONSTRUCTOR
                if is_constructor
                else JavaMethodKind.METHOD
            ),
            return_type=(
                None
                if is_constructor
                else self._field_text(node, "type", source)
            ),
            access_modifier=self._extract_access_modifier(
                node
            ),
            modifiers=modifiers,
            annotations=annotations,
            throws=self._extract_throws(node, source),
            type_parameters=self._extract_type_parameters(node, source),
            calls=self._extract_calls(body, source),
            parameters=parameters,
            location=get_source_location(node),
            body_location=(
                get_source_location(body)
                if body is not None
                else None
            ),
        )

    def _extract_calls(self, body: Node | None, source: bytes) -> list[CallSite]:
        calls = []

        def visit(node: Node) -> None:
            if node.type in CLASS_KINDS:
                return
            if node.type == "method_invocation":
                calls.append(self._make_call_site(node, source))
            for child in node.named_children:
                visit(child)

        if body is not None:
            visit(body)
        return calls

    def _make_call_site(self, node: Node, source: bytes) -> CallSite:
        name_node = node.child_by_field_name("name")
        object_node = node.child_by_field_name("object")
        arguments_node = node.child_by_field_name("arguments")
        return CallSite(
            name=get_node_text(name_node, source),
            receiver=get_node_text(object_node, source),
            arguments=(
                [get_node_text(argument, source) or ""
                 for argument in arguments_node.named_children]
                if arguments_node is not None else []
            ),
            expression=get_node_text(node, source) or "",
            location=get_source_location(node),
        )

    def _extract_parameter(
        self,
        node: Node,
        source: bytes,
    ) -> JavaParameter | None:

        name = self._field_text(node, "name", source)
        if name is None:
            declarator = next(
                (child for child in node.named_children
                 if child.type == "variable_declarator"),
                None,
            )
            name = self._field_text(declarator, "name", source) if declarator else None
        type_annotation = self._field_text(node, "type", source)
        if node.type == "spread_parameter":
            type_node = next(
                (child for child in node.named_children
                 if child.type not in {"variable_declarator", "modifiers"}),
                None,
            )
            type_annotation = (get_node_text(type_node, source) + "...") if type_node else None

        if name is None:
            return None

        return JavaParameter(
            name=name,
            type_annotation=type_annotation,
            annotations=self._extract_annotations(node, source),
            modifiers=[modifier for modifier in self._extract_modifiers(node)],
            location=get_source_location(node),
        )

    def _extract_annotations(self, node: Node, source: bytes) -> list[JavaAnnotation]:
        annotations = []
        modifiers_node = next(
            (child for child in node.named_children if child.type == "modifiers"),
            None,
        )
        if modifiers_node is None:
            return annotations
        for child in modifiers_node.named_children:
            if child.type not in {"annotation", "marker_annotation"}:
                continue
            name = self._field_text(child, "name", source)
            if name is None:
                continue
            arguments_node = child.child_by_field_name("arguments")
            arguments = (
                [get_node_text(argument, source) or ""
                 for argument in arguments_node.named_children]
                if arguments_node is not None else []
            )
            annotations.append(JavaAnnotation(
                name=name,
                arguments=arguments,
                location=get_source_location(child),
            ))
        return annotations

    def _extract_throws(self, node: Node, source: bytes) -> list[str]:
        throws = next(
            (child for child in node.named_children if child.type == "throws"),
            None,
        )
        return [get_node_text(child, source) or "" for child in throws.named_children] if throws else []

    def _extract_type_parameters(self, node: Node, source: bytes) -> list[str]:
        parameters = node.child_by_field_name("type_parameters")
        return [get_node_text(child, source) or "" for child in parameters.named_children] if parameters else []

    def _extract_modifiers(
        self,
        node: Node,
    ) -> list[JavaModifier]:

        modifiers_node = next(
            (
                child
                for child in node.named_children
                if child.type == "modifiers"
            ),
            None,
        )

        if modifiers_node is None:
            return []

        result = []

        for child in modifiers_node.children:
            modifier = MODIFIERS.get(child.type)

            if modifier is not None:
                result.append(modifier)

        return result

    @staticmethod
    def _extract_access_modifier(
        node: Node,
    ) -> JavaAccessModifier | None:

        modifiers_node = next(
            (
                child
                for child in node.named_children
                if child.type == "modifiers"
            ),
            None,
        )

        if modifiers_node is None:
            return None

        for child in modifiers_node.children:
            access = ACCESS_MODIFIERS.get(child.type)

            if access is not None:
                return access

        return None

    @staticmethod
    def _find_body(node: Node) -> Node | None:

        for child in node.named_children:
            if child.type.endswith("_body"):
                return child

        return None

    @staticmethod
    def _field_text(
        node: Node,
        field_name: str,
        source: bytes,
    ) -> str | None:

        child = node.child_by_field_name(field_name)
        return get_node_text(child, source)

    @staticmethod
    def _extract_parse_errors(root: Node):
        from codeguardian.parsers.ast_utils import (
            collect_parse_errors,
        )

        return collect_parse_errors(root)
