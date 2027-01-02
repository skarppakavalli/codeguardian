import pytest

from codeguardian.models.common import Language
from codeguardian.models.repository import SourceFile
from codeguardian.parsers.python_extractor import PythonExtractor


@pytest.fixture
def source_file():
    return SourceFile(id="file-001", repository_id="repo-001", relative_path="pkg/mod.py", language=Language.PYTHON)


def test_extract_module_docstring_imports_and_relative_imports(source_file):
    result = PythonExtractor().extract(source_file, b'"""Docs"""\nimport os as operating\nfrom ..util import helper as h\n')
    assert result.module_name == "pkg.mod"
    assert result.documentation == '"""Docs"""'
    assert result.imports[0].module == "os"
    assert result.imports[0].alias == "operating"
    assert result.imports[1].module == "util"
    assert result.imports[1].name == "helper"
    assert result.imports[1].relative_level == 2


def test_extract_multiple_and_wildcard_imports(source_file):
    result = PythonExtractor().extract(
        source_file,
        b"import os, sys as system\nfrom package import *\n"
        b"from . import helper\nfrom ... import other\n",
    )
    assert [(item.module, item.alias) for item in result.imports[:2]] == [
        ("os", None), ("sys", "system")
    ]
    assert result.imports[2].is_wildcard is True
    assert result.imports[2].module == "package"
    assert result.imports[3].module == ""
    assert result.imports[3].name == "helper"
    assert result.imports[3].relative_level == 1
    assert result.imports[4].name == "other"
    assert result.imports[4].relative_level == 3


def test_extract_classes_inheritance_decorators_methods_and_parameters(source_file):
    source = b'''\n@decorator("x")\nclass Child(Base, mix.Base):\n    @classmethod\n    async def build(cls, value: int = 1, *, flag: bool = False, **kwargs: object) -> Child:\n        pass\n\n    def __init__(self, *args: str, **kwargs: object):\n        pass\n'''
    result = PythonExtractor().extract(source_file, source)
    cls = result.classes[0]
    assert cls.name == "Child"
    assert cls.base_classes == ["Base", "mix.Base"]
    assert cls.decorators[0].name == "decorator"
    assert [method.name for method in cls.methods] == ["build", "__init__"]
    method = cls.methods[0]
    assert method.is_async is True
    assert method.return_type == "Child"
    assert [(p.name, p.kind, p.type_annotation, p.default_value) for p in method.parameters] == [
        ("cls", "positional_or_keyword", None, None), ("value", "positional_or_keyword", "int", "1"),
        ("flag", "keyword_only", "bool", "False"), ("**kwargs", "var_keyword", "object", None)]


def test_extract_top_level_functions_locations_and_empty_file(source_file):
    result = PythonExtractor().extract(source_file, b"def add(a, /, b=2, *, c: int=3):\n    return a\n\nasync def run():\n    pass\n")
    assert [f.name for f in result.functions] == ["add", "run"]
    assert result.functions[0].parameters[1].default_value == "2"
    assert result.functions[0].parameters[2].kind == "keyword_only"
    assert result.functions[0].parameters[2].type_annotation == "int"
    assert result.functions[0].location.start_line == 1
    assert result.functions[1].is_async is True
    assert PythonExtractor().extract(source_file, b"").functions == []


def test_parameter_kinds_and_typed_variadics(source_file):
    result = PythonExtractor().extract(
        source_file,
        b"def f(only, /, either, *args: str, keyword: int, **kwargs: object):\n"
        b"    pass\n",
    )
    assert [(p.name, p.kind) for p in result.functions[0].parameters] == [
        ("only", "positional_only"),
        ("either", "positional_or_keyword"),
        ("*args", "var_positional"),
        ("keyword", "keyword_only"),
        ("**kwargs", "var_keyword"),
    ]


def test_declaration_boundaries_and_decorators(source_file):
    result = PythonExtractor().extract(source_file, b'''\n# before\n@outer.decorator\n@simple\nclass C:\n    @one\n    @two(1)\n    def method(self):\n        def nested():\n            pass\n        class Inner:\n            pass\n        return nested\n\ndef top():\n    def nested_top():\n        pass\n    class NestedTop:\n        pass\n''')
    assert [item.name for item in result.classes] == ["C"]
    assert [item.name for item in result.functions] == ["top"]
    assert [item.name for item in result.classes[0].methods] == ["method"]
    assert [item.name for item in result.classes[0].decorators] == [
        "outer.decorator", "simple"
    ]
    assert [item.name for item in result.classes[0].methods[0].decorators] == [
        "one", "two"
    ]


def test_multiline_declarations_and_docstring_after_comments(source_file):
    source = b"#!/usr/bin/env python\n# -*- coding: utf-8 -*-\n\"\"\"module docs\"\"\"\n"
    source += b"class C(\n    Base\n):\n    def f(\n        self, value: list[\n            int\n        ]\n    ) -> dict[str, int]:\n        pass\n"
    result = PythonExtractor().extract(source_file, source)
    assert result.documentation == '"""module docs"""'
    assert result.classes[0].base_classes == ["Base"]
    assert result.classes[0].methods[0].parameters[1].type_annotation == "list[\n            int\n        ]"
    assert result.classes[0].methods[0].return_type == "dict[str, int]"


def test_module_names_for_init_files():
    extractor = PythonExtractor()
    root = SourceFile(id="root", repository_id="repo", relative_path="__init__.py", language=Language.PYTHON)
    nested = SourceFile(id="nested", repository_id="repo", relative_path="pkg/sub/__init__.py", language=Language.PYTHON)
    assert extractor.extract(root, b"").module_name == ""
    assert extractor.extract(nested, b"").module_name == "pkg.sub"


def test_extract_parse_errors(source_file):
    result = PythonExtractor().extract(source_file, b"def broken(\n")
    assert result.parse_errors


def test_extract_module_and_class_attributes(source_file):
    result = PythonExtractor().extract(source_file, b'''\nmodule_value = 1\ntyped_value: int = 2\nfirst = second = 3\nclass C:\n    class_value = 4\n    typed_class: str = "x"\n''')
    assert [(a.name, a.kind.value, a.initial_value) for a in result.attributes] == [
        ("module_value", "module", "1"),
        ("typed_value", "module", "2"),
        ("first", "module", "second = 3"),
        ("second", "module", "3"),
    ]
    assert [(a.name, a.kind.value, a.type_annotation) for a in result.classes[0].attributes] == [
        ("class_value", "class", None),
        ("typed_class", "class", "str"),
    ]


def test_extract_instance_attributes_and_receivers(source_file):
    result = PythonExtractor().extract(source_file, b'''\nclass C:\n    def update(self, value):\n        self.value = value\n        self.cache: dict[str, int] = {}\n        cls.instance = value\n        local = value\n        if value:\n            self.conditional = value\n        for item in value:\n            self.looped = item\n''')
    attributes = result.classes[0].methods[0].attributes
    assert [(a.name, a.receiver, a.type_annotation, a.initial_value) for a in attributes] == [
        ("value", "self", None, "value"),
        ("cache", "self", "dict[str, int]", "{}"),
        ("instance", "cls", None, "value"),
        ("conditional", "self", None, "value"),
        ("looped", "self", None, "item"),
    ]


def test_attributes_are_scope_bounded_and_empty_collections_are_independent(source_file):
    result = PythonExtractor().extract(source_file, b'''\nclass C:\n    def method(self):\n        local = 1\n        self.value = 2\n\ndef function():\n    local = 3\n''')
    assert [a.name for a in result.attributes] == []
    assert [a.name for a in result.classes[0].attributes] == []
    assert [a.name for a in result.functions[0].attributes] == []
    assert [a.name for a in result.classes[0].methods[0].attributes] == ["value"]

    assert result.functions[0].attributes is not result.classes[0].methods[0].attributes


def test_nested_declarations_and_qualified_names(source_file):
    result = PythonExtractor().extract(source_file, b'''\nclass Outer:\n    class Inner:\n        def method(self):\n            pass\n\ndef outer():\n    @decorated\n    def inner():\n        def deepest():\n            pass\n        return deepest\n    @nested_class_decorator\n    class Local:\n        def method(self):\n            pass\n''')
    outer_class = result.classes[0]
    inner_class = outer_class.nested_classes[0]
    outer_function = result.functions[0]
    inner_function = outer_function.nested_functions[0]
    local_class = outer_function.nested_classes[0]

    assert outer_class.qualified_name == "pkg.mod.Outer"
    assert inner_class.qualified_name == "pkg.mod.Outer.Inner"
    assert inner_class.methods[0].qualified_name == "pkg.mod.Outer.Inner.method"
    assert outer_function.qualified_name == "pkg.mod.outer"
    assert inner_function.qualified_name == "pkg.mod.outer.inner"
    assert inner_function.nested_functions[0].qualified_name == "pkg.mod.outer.inner.deepest"
    assert local_class.qualified_name == "pkg.mod.outer.Local"
    assert local_class.decorators[0].name == "nested_class_decorator"
    assert local_class.methods[0].qualified_name == "pkg.mod.outer.Local.method"
    assert [item.name for item in result.classes] == ["Outer"]
    assert [item.name for item in result.functions] == ["outer"]


def test_nested_declaration_collections_are_independent(source_file):
    result = PythonExtractor().extract(source_file, b"def one():\n    def two():\n        pass\n")
    assert result.functions[0].nested_functions[0].nested_functions == []
    assert result.functions[0].nested_classes == []


def test_call_sites_preserve_names_receivers_arguments_and_expression(source_file):
    result = PythonExtractor().extract(source_file, b'''\ndef run(value):\n    return process(get_customer(), limit=10, *value, **options)\n''')
    calls = result.functions[0].calls
    assert [(call.name, call.receiver) for call in calls] == [
        ("process", None), ("get_customer", None)
    ]
    assert calls[0].arguments == ["get_customer()", "limit=10", "*value", "**options"]
    assert calls[0].expression == "process(get_customer(), limit=10, *value, **options)"
    assert calls[0].location.start_line == 3


def test_attribute_and_complex_receiver_calls(source_file):
    result = PythonExtractor().extract(source_file, b'''\ndef run():\n    service.run()\n    package.service.run()\n    factory().run()\n''')
    calls = result.functions[0].calls
    assert [(call.name, call.receiver, call.expression) for call in calls] == [
        ("run", "service", "service.run()"),
        ("run", "package.service", "package.service.run()"),
        ("run", "factory()", "factory().run()"),
        ("factory", None, "factory()"),
    ]


def test_calls_in_expressions_and_nested_scopes_do_not_leak(source_file):
    result = PythonExtractor().extract(source_file, b'''\nclass Outer:\n    def method(self, values):\n        if check(values):\n            handle(values)\n        items = [transform(value) for value in values if accept(value)]\n        return (lambda item: convert(item))(values)\n\ndef outer():\n    parent()\n    def inner():\n        child()\n    class Inner:\n        def method(self):\n            nested_class_call()\n''')
    method_calls = [call.name for call in result.classes[0].methods[0].calls]
    assert method_calls == [
        "check", "handle", "transform", "accept", None, "convert"
    ]
    assert [call.name for call in result.functions[0].calls] == ["parent"]
    assert [call.name for call in result.functions[0].nested_functions[0].calls] == ["child"]
    assert [call.name for call in result.functions[0].nested_classes[0].methods[0].calls] == [
        "nested_class_call"
    ]


def test_multiline_and_empty_function_call_sites(source_file):
    result = PythonExtractor().extract(source_file, b'''\ndef run():\n    execute(\n        value,\n        limit=10,\n    )\n\ndef empty():\n    pass\n''')
    assert result.functions[0].calls[0].expression == "execute(\n        value,\n        limit=10,\n    )"
    assert result.functions[0].calls[0].arguments == ["value", "limit=10"]
    assert result.functions[1].calls == []
