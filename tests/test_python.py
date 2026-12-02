import pytest

from codeguardian.models.common import (
    Language,
    Parameter,
    SourceLocation,
)
from codeguardian.models.python import (
    PythonAttribute,
    PythonAttributeKind,
    PythonClass,
    PythonDecorator,
    PythonFunction,
    PythonSourceFile,
    PythonNameConvention,
    classify_python_name,
)


def test_standalone_python_function():
    function = PythonFunction(
        name="calculate",
        parameters=[
            Parameter(
                name="value",
                type_annotation="int",
            )
        ],
        return_type="int",
        location=SourceLocation(
            start_line=1,
            end_line=3,
        ),
    )

    source_file = PythonSourceFile(
        id="file-001",
        repository_id="repo-001",
        relative_path="utils.py",
        module_name="utils",
        functions=[function],
    )

    assert source_file.language == Language.PYTHON
    assert source_file.functions[0].name == "calculate"


def test_python_class_with_static_method():
    location = SourceLocation(
        start_line=1,
        end_line=10,
    )

    method = PythonFunction(
        name="multiply",
        decorators=[
            PythonDecorator(
                name="staticmethod",
                location=location,
            )
        ],
        location=location,
    )

    python_class = PythonClass(
        name="Calculator",
        methods=[method],
        location=location,
    )

    assert python_class.methods[0].name == "multiply"
    assert (
        python_class.methods[0].decorators[0].name
        == "staticmethod"
    )


def test_python_async_function():
    function = PythonFunction(
        name="fetch_user",
        is_async=True,
        location=SourceLocation(
            start_line=1,
            end_line=5,
        ),
    )

    assert function.is_async is True


def test_python_instance_attribute():
    attribute = PythonAttribute(
        name="repository",
        kind=PythonAttributeKind.INSTANCE,
        initial_value="repository",
        location=SourceLocation(
            start_line=5,
            end_line=5,
        ),
    )

    assert attribute.kind == PythonAttributeKind.INSTANCE


def test_python_nested_function():
    location = SourceLocation(
        start_line=1,
        end_line=10,
    )

    outer = PythonFunction(
        name="outer",
        nested_functions=[
            PythonFunction(
                name="inner",
                location=location,
            )
        ],
        location=location,
    )

    assert outer.nested_functions[0].name == "inner"


def test_python_model_serialization():
    source_file = PythonSourceFile(
        id="file-001",
        repository_id="repo-001",
        relative_path="main.py",
    )

    serialized = source_file.model_dump_json()

    restored = PythonSourceFile.model_validate_json(
        serialized
    )

    assert restored == source_file



@pytest.mark.parametrize(
    "name, expected",
    [
        ("calculate", PythonNameConvention.PUBLIC),
        ("_calculate", PythonNameConvention.NON_PUBLIC),
        ("__calculate", PythonNameConvention.PRIVATE_STYLE),
        ("__init__", PythonNameConvention.SPECIAL),
        ("__str__", PythonNameConvention.SPECIAL),
        ("class_", PythonNameConvention.PUBLIC),
    ],
)
def test_python_name_convention(name, expected):
    assert classify_python_name(name) == expected


def test_python_attribute_name_convention():
    attribute = PythonAttribute(
        name="__password",
        kind=PythonAttributeKind.INSTANCE,
        location=SourceLocation(
            start_line=1,
            end_line=1,
        ),
    )

    assert (
        attribute.name_convention
        == PythonNameConvention.PRIVATE_STYLE
    )


def test_name_convention_serialization():
    function = PythonFunction(
        name="_calculate",
        location=SourceLocation(
            start_line=1,
            end_line=3,
        ),
    )

    serialized = function.model_dump_json()

    restored = PythonFunction.model_validate_json(
        serialized
    )

    assert restored == function
    assert (
        restored.name_convention
        == PythonNameConvention.NON_PUBLIC
    )