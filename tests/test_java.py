import pytest
from pydantic import ValidationError

from codeguardian.models.common import (
    CallSite,
    Language,
    SourceLocation,
)

from codeguardian.models.java import (
    JavaClass,
    JavaMethod,
    JavaMethodKind,
    JavaParameter,
    JavaSourceFile,
    JavaTypeKind,
    JavaAccessModifier,
    JavaModifier,
    JavaAttribute,
)


def test_java_class_with_method():
    location = SourceLocation(
        start_line=1,
        end_line=10,
    )

    method = JavaMethod(
        name="findOwner",
        return_type="Owner",
        access_modifier=JavaAccessModifier.PUBLIC,
        parameters=[
            JavaParameter(
                name="id",
                type_annotation="Long",
            )
        ],
        calls=[
            CallSite(
                name="findById",
                receiver="repository",
                arguments=["id"],
                expression="repository.findById(id)",
                location=location,
            )
        ],
        location=location,
    )

    java_class = JavaClass(
        name="OwnerService",
        methods=[method],
        location=location,
    )

    source_file = JavaSourceFile(
        id="file-001",
        repository_id="repo-001",
        relative_path="OwnerService.java",
        package_name="com.example",
        classes=[java_class],
    )

    assert source_file.language == Language.JAVA
    assert source_file.classes[0].name == "OwnerService"

    extracted_method = source_file.classes[0].methods[0]

    assert extracted_method.name == "findOwner"
    assert extracted_method.parameters[0].name == "id"
    assert extracted_method.calls[0].name == "findById"


def test_java_constructor():
    constructor = JavaMethod(
        name="OwnerService",
        kind=JavaMethodKind.CONSTRUCTOR,
        location=SourceLocation(
            start_line=1,
            end_line=3,
        ),
    )

    assert constructor.return_type is None
    assert constructor.kind == JavaMethodKind.CONSTRUCTOR


def test_java_interface():
    interface = JavaClass(
        name="CombinedRepository",
        kind=JavaTypeKind.INTERFACE,
        extends=["ReadRepository", "WriteRepository"],
        location=SourceLocation(
            start_line=1,
            end_line=5,
        ),
    )

    assert interface.kind == JavaTypeKind.INTERFACE
    assert len(interface.extends) == 2


def test_java_nested_class():
    location = SourceLocation(
        start_line=1,
        end_line=10,
    )

    outer = JavaClass(
        name="Outer",
        nested_classes=[
            JavaClass(
                name="Inner",
                location=location,
            )
        ],
        location=location,
    )

    assert outer.nested_classes[0].name == "Inner"


def test_java_file_rejects_python_language():
    with pytest.raises(ValidationError):
        JavaSourceFile(
            id="file-001",
            repository_id="repo-001",
            relative_path="Example.java",
            language=Language.PYTHON,
        )

def test_java_attribute_modifiers():
    attribute = JavaAttribute(
        name="MAX_USERS",
        type_annotation="int",
        access_modifier=JavaAccessModifier.PRIVATE,
        modifiers=[
            JavaModifier.STATIC,
            JavaModifier.FINAL,
        ],
        initial_value="100",
        location=SourceLocation(
            start_line=1,
            end_line=1,
        ),
    )

    assert attribute.access_modifier == JavaAccessModifier.PRIVATE
    assert JavaModifier.STATIC in attribute.modifiers
    assert JavaModifier.FINAL in attribute.modifiers


def test_invalid_java_modifier():
    with pytest.raises(ValidationError):
        JavaMethod(
            name="calculate",
            modifiers=["statc"],
            location=SourceLocation(
                start_line=1,
                end_line=5,
            ),
        )


def test_implicit_java_access_modifier():
    method = JavaMethod(
        name="findOwner",
        location=SourceLocation(
            start_line=1,
            end_line=5,
        ),
    )

    assert method.access_modifier is None