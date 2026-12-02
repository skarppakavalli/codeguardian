from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import Field

from .common import (
    BaseSchema,
    CallSite,
    ImportInfo,
    Language,
    Parameter,
    SourceLocation,
)
from .repository import SourceFile


class JavaTypeKind(StrEnum):
    CLASS = "class"
    INTERFACE = "interface"
    ENUM = "enum"
    RECORD = "record"
    ANNOTATION = "annotation"


class JavaMethodKind(StrEnum):
    METHOD = "method"
    CONSTRUCTOR = "constructor"

class JavaAccessModifier(StrEnum):
    PUBLIC = "public"
    PROTECTED = "protected"
    PRIVATE = "private"


class JavaModifier(StrEnum):
    STATIC = "static"
    FINAL = "final"
    ABSTRACT = "abstract"
    SYNCHRONIZED = "synchronized"
    VOLATILE = "volatile"
    TRANSIENT = "transient"
    NATIVE = "native"
    SEALED = "sealed"
    NON_SEALED = "non-sealed"
    STRICTFP = "strictfp"
    DEFAULT = "default"

class JavaAnnotation(BaseSchema):
    name: str
    arguments: list[str] = Field(default_factory=list)
    location: SourceLocation


class JavaParameter(Parameter):
    annotations: list[JavaAnnotation] = Field(
        default_factory=list
    )
    modifiers: list[JavaModifier] = Field(default_factory=list) #Parameters do not have access modifiers.


class JavaAttribute(BaseSchema):
    name: str
    type_annotation: str
    access_modifier: JavaAccessModifier | None = None
    modifiers: list[JavaModifier] = Field(default_factory=list)
    initial_value: str | None = None
    annotations: list[JavaAnnotation] = Field(
        default_factory=list
    )
    location: SourceLocation


class JavaMethod(BaseSchema):
    name: str
    kind: JavaMethodKind = JavaMethodKind.METHOD
    return_type: str | None = None
    access_modifier: JavaAccessModifier | None = None
    modifiers: list[JavaModifier] = Field(default_factory=list)
    parameters: list[JavaParameter] = Field(
        default_factory=list
    )
    annotations: list[JavaAnnotation] = Field(
        default_factory=list
    )
    throws: list[str] = Field(default_factory=list)
    type_parameters: list[str] = Field(
        default_factory=list
    )

    documentation: str | None = None
    calls: list[CallSite] = Field(default_factory=list)

    location: SourceLocation
    body_location: SourceLocation | None = None


class JavaClass(BaseSchema):
    name: str
    kind: JavaTypeKind = JavaTypeKind.CLASS
    access_modifier: JavaAccessModifier | None = None
    modifiers: list[JavaModifier] = Field(default_factory=list)
    extends: list[str] = Field(default_factory=list)
    implements: list[str] = Field(default_factory=list)
    type_parameters: list[str] = Field(
        default_factory=list
    )

    annotations: list[JavaAnnotation] = Field(
        default_factory=list
    )
    attributes: list[JavaAttribute] = Field(
        default_factory=list
    )
    methods: list[JavaMethod] = Field(default_factory=list)
    nested_classes: list[JavaClass] = Field(
        default_factory=list
    )

    documentation: str | None = None
    location: SourceLocation


class JavaSourceFile(SourceFile):
    language: Literal[Language.JAVA] = Language.JAVA
    package_name: str | None = None
    imports: list[ImportInfo] = Field(default_factory=list)
    classes: list[JavaClass] = Field(default_factory=list)
