import pytest

from codeguardian.models.common import Language
from codeguardian.models.repository import SourceFile
from codeguardian.parsers.java_extractor import JavaExtractor


@pytest.fixture
def extractor():
    return JavaExtractor()


@pytest.fixture
def source_file():
    return SourceFile(
        id="file-001",
        repository_id="repo-001",
        relative_path="OwnerService.java",
        language=Language.JAVA,
    )


def test_extract_package_and_imports(extractor, source_file):
    source = b"""
    package com.example;
    import java.util.List;

    public class OwnerService {}
    """

    result = extractor.extract(source_file, source)

    assert result.package_name == "com.example"
    assert len(result.imports) == 1
    assert result.imports[0].module == "java.util.List"


def test_extract_class(extractor, source_file):
    source = b"""
    package com.example;

    public class OwnerService {}
    """

    result = extractor.extract(source_file, source)

    assert len(result.classes) == 1

    owner_class = result.classes[0]
    assert owner_class.name == "OwnerService"
    assert owner_class.kind.value == "class"
    assert owner_class.access_modifier.value == "public"


def test_extract_attribute(extractor, source_file):
    source = b"""
    public class OwnerService {
        private String name;
    }
    """

    result = extractor.extract(source_file, source)

    attribute = result.classes[0].attributes[0]

    assert attribute.name == "name"
    assert attribute.type_annotation == "String"
    assert attribute.access_modifier.value == "private"


def test_extract_method_and_parameter(extractor, source_file):
    source = b"""
    public class OwnerService {
        public Owner findOwner(Long id) {
            return null;
        }
    }
    """

    result = extractor.extract(source_file, source)

    method = result.classes[0].methods[0]

    assert method.name == "findOwner"
    assert method.return_type == "Owner"
    assert len(method.parameters) == 1
    assert method.parameters[0].name == "id"
    assert method.parameters[0].type_annotation == "Long"
    assert method.access_modifier.value == "public"


def test_extract_constructor(extractor, source_file):
    source = b"""
    public class OwnerService {
        public OwnerService(String name) {}
    }
    """

    result = extractor.extract(source_file, source)

    constructor = result.classes[0].methods[0]

    assert constructor.name == "OwnerService"
    assert constructor.kind.value == "constructor"
    assert len(constructor.parameters) == 1
    assert constructor.parameters[0].name == "name"


def test_extract_multiple_classes(extractor, source_file):
    source = b"""
    class Owner {}
    class OwnerService {}
    """

    result = extractor.extract(source_file, source)

    assert len(result.classes) == 2
    assert [cls.name for cls in result.classes] == [
        "Owner",
        "OwnerService",
    ]


def test_extract_parse_errors(extractor, source_file):
    source = b"""
    public class OwnerService {
        public void broken( {
    }
    """

    result = extractor.extract(source_file, source)

    assert result.parse_errors


def test_extract_java_declaration_details(extractor, source_file):
    source = b'''\nimport static java.util.Collections.emptyList;\nimport java.util.*;\n@TypeAnn(value = @Nested(x = 1))\npublic class Example<T> {\n    @FieldAnn("field") private static List<String> values = new ArrayList<>(), other;\n    @MethodAnn public static <X> X convert(@ParamAnn final String value, int... items) throws IOException, RuntimeException {\n        return valueOf(value);\n    }\n    @ConstructorAnn Example(@ParamAnn String value) throws IOException {}\n}\ninterface Worker { default void run() {} static int count() { return 1; } }\nenum Mode { FAST, SAFE }\nrecord Point(int x, int y) {}\n@interface Marker { String value(); }\n'''
    result = extractor.extract(source_file, source)

    assert [item.module for item in result.imports] == [
        "java.util.Collections.emptyList", "java.util"
    ]
    assert result.imports[0].is_static is True
    assert result.imports[1].is_wildcard is True

    example = result.classes[0]
    assert example.kind.value == "class"
    assert example.type_parameters == ["T"]
    assert example.annotations[0].name == "TypeAnn"
    assert example.annotations[0].arguments == ["value = @Nested(x = 1)"]
    assert [field.name for field in example.attributes] == ["values", "other"]
    assert example.attributes[0].annotations[0].name == "FieldAnn"
    assert example.attributes[0].initial_value == "new ArrayList<>()"
    assert example.attributes[1].initial_value is None

    method = example.methods[0]
    assert method.annotations[0].name == "MethodAnn"
    assert method.modifiers[0].value == "static"
    assert method.type_parameters == ["X"]
    assert method.throws == ["IOException", "RuntimeException"]
    assert method.parameters[0].annotations[0].name == "ParamAnn"
    assert method.parameters[0].modifiers == ["final"]
    assert method.parameters[1].name == "items"
    assert method.parameters[1].type_annotation == "int..."

    constructor = example.methods[1]
    assert constructor.kind.value == "constructor"
    assert constructor.return_type is None
    assert constructor.throws == ["IOException"]

    assert [item.kind.value for item in result.classes] == [
        "class", "interface", "enum", "record", "annotation"
    ]
    assert [method.name for method in result.classes[1].methods] == ["run", "count"]


def test_extract_empty_and_package_import_only_files(extractor, source_file):
    empty = extractor.extract(source_file, b"")
    assert empty.classes == []
    assert empty.imports == []
    only_imports = extractor.extract(
        source_file,
        b"package example.pkg;\nimport java.util.List;\n",
    )
    assert only_imports.package_name == "example.pkg"
    assert only_imports.classes == []
    assert len(only_imports.imports) == 1


def test_extract_nested_named_types_without_flattening(extractor, source_file):
    source = b'''\nclass Outer {\n    int outerField;\n    void outerMethod() {}\n    @NestedTypeAnn static class Inner {\n        private int innerField;\n        Inner() {}\n        void innerMethod() {}\n        interface NestedContract { void execute(); }\n        enum Mode { FAST }\n        record Point(int x) {}\n        @interface Marker {}\n    }\n    class Sibling {}\n}\n'''
    result = extractor.extract(source_file, source)

    assert [item.name for item in result.classes] == ["Outer"]
    outer = result.classes[0]
    assert [item.name for item in outer.attributes] == ["outerField"]
    assert [item.name for item in outer.methods] == ["outerMethod"]
    assert [item.name for item in outer.nested_classes] == ["Inner", "Sibling"]

    inner = outer.nested_classes[0]
    assert inner.annotations[0].name == "NestedTypeAnn"
    assert [item.name for item in inner.attributes] == ["innerField"]
    assert [item.name for item in inner.methods] == ["Inner", "innerMethod"]
    assert [item.name for item in inner.nested_classes] == [
        "NestedContract", "Mode", "Point", "Marker"
    ]
    assert inner.nested_classes[0].methods[0].name == "execute"
    assert inner.nested_classes[1].kind.value == "enum"
    assert inner.nested_classes[2].kind.value == "record"
    assert inner.nested_classes[3].kind.value == "annotation"


def test_extract_nested_type_parse_errors(extractor, source_file):
    result = extractor.extract(source_file, b"class Outer { class Inner { void broken( } }")
    assert result.parse_errors
    assert result.classes[0].nested_classes[0].name == "Inner"


def test_extract_java_inheritance_and_interfaces(extractor, source_file):
    source = b'''\nclass Example<T> extends BaseService<Customer<T>>\n        implements CustomerOperations, Auditable<Record> {}\ninterface Contract extends First, Second<Payload> {}\nclass Outer {\n    class Inner extends Parent<InnerValue> implements NestedContract {}\n    interface NestedInterface extends Left, Right {}\n}\nclass Plain {}\n'''
    result = extractor.extract(source_file, source)

    example = result.classes[0]
    assert example.extends == ["BaseService<Customer<T>>"]
    assert example.implements == ["CustomerOperations", "Auditable<Record>"]

    contract = result.classes[1]
    assert contract.extends == ["First", "Second<Payload>"]
    assert contract.implements == []

    outer = result.classes[2]
    inner = outer.nested_classes[0]
    nested_interface = outer.nested_classes[1]
    assert inner.extends == ["Parent<InnerValue>"]
    assert inner.implements == ["NestedContract"]
    assert nested_interface.extends == ["Left", "Right"]
    assert nested_interface.implements == []
    assert result.classes[3].extends == []
    assert result.classes[3].implements == []


def test_extract_java_method_invocations(extractor, source_file):
    source = b'''\nclass Outer {\n    void run(int value) {\n        service.findById(value);\n        this.save(entity);\n        Repository.<Customer>findAll();\n        new CustomerService().getCustomer();\n        process(loadData(), limit);\n        if (check(value)) { handle(value); }\n        for (Item item : items()) { item.process(); }\n    }\n    class Inner {\n        void nested() { nestedCall(); }\n    }\n}\n'''
    result = extractor.extract(source_file, source)
    calls = result.classes[0].methods[0].calls
    assert [(call.name, call.receiver) for call in calls] == [
        ("findById", "service"),
        ("save", "this"),
        ("findAll", "Repository"),
        ("getCustomer", "new CustomerService()"),
        ("process", None),
        ("loadData", None),
        ("check", None),
        ("handle", None),
        ("items", None),
        ("process", "item"),
    ]
    assert calls[0].arguments == ["value"]
    assert calls[2].expression == "Repository.<Customer>findAll()"
    assert calls[4].arguments == ["loadData()", "limit"]
    assert calls[4].location.start_line == 8
    assert [call.name for call in result.classes[0].nested_classes[0].methods[0].calls] == [
        "nestedCall"
    ]
    assert [call.name for call in result.classes[0].nested_classes[0].methods[0].calls] != [
        call.name for call in result.classes[0].methods[0].calls
    ]


def test_java_call_sites_preserve_multiline_arguments_and_empty_methods(
    extractor, source_file
):
    source = b'''\nclass Example {\n    void run() {\n        execute(\n            first(),\n            second\n        );\n    }\n    void empty() {}\n}\n'''
    result = extractor.extract(source_file, source)
    call = result.classes[0].methods[0].calls[0]
    assert call.name == "execute"
    assert call.expression == "execute(\n            first(),\n            second\n        )"
    assert call.arguments == ["first()", "second"]
    assert result.classes[0].methods[1].calls == []
