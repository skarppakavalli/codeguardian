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

class PythonNameConvention(StrEnum):
    PUBLIC = "public"
    NON_PUBLIC = "non_public"
    PRIVATE_STYLE = "private_style"
    SPECIAL = "special"


def classify_python_name(name: str) -> PythonNameConvention:
    if (
        len(name) > 4
        and name.startswith("__")
        and name.endswith("__")
    ):
        return PythonNameConvention.SPECIAL

    if name.startswith("__") and not name.endswith("__"):
        return PythonNameConvention.PRIVATE_STYLE

    if name.startswith("_"):
        return PythonNameConvention.NON_PUBLIC

    return PythonNameConvention.PUBLIC

class PythonNamedEntity(BaseSchema):
    name: str
    qualified_name: str | None = None

    @property
    def name_convention(self) -> PythonNameConvention:
        return classify_python_name(self.name)

class PythonAttributeKind(StrEnum):
    CLASS = "class"
    INSTANCE = "instance"
    MODULE = "module"


class PythonDecorator(BaseSchema):
    name: str
    arguments: list[str] = Field(default_factory=list)
    location: SourceLocation


class PythonAttribute(PythonNamedEntity):
    kind: PythonAttributeKind
    receiver: str | None = None
    type_annotation: str | None = None
    initial_value: str | None = None
    location: SourceLocation


class PythonFunction(PythonNamedEntity):
    is_async: bool = False

    parameters: list[Parameter] = Field(
        default_factory=list
    )
    return_type: str | None = None

    decorators: list[PythonDecorator] = Field(
        default_factory=list
    )
    calls: list[CallSite] = Field(default_factory=list)
    attributes: list[PythonAttribute] = Field(default_factory=list)

    nested_functions: list[PythonFunction] = Field(
        default_factory=list
    )
    nested_classes: list[PythonClass] = Field(default_factory=list)

    documentation: str | None = None
    location: SourceLocation
    body_location: SourceLocation | None = None


class PythonClass(PythonNamedEntity):
    base_classes: list[str] = Field(default_factory=list)

    decorators: list[PythonDecorator] = Field(
        default_factory=list
    )
    attributes: list[PythonAttribute] = Field(
        default_factory=list
    )
    methods: list[PythonFunction] = Field(
        default_factory=list
    )
    nested_classes: list[PythonClass] = Field(
        default_factory=list
    )

    documentation: str | None = None
    location: SourceLocation


class PythonSourceFile(SourceFile):
    language: Literal[Language.PYTHON] = Language.PYTHON
    module_name: str | None = None

    imports: list[ImportInfo] = Field(default_factory=list)
    classes: list[PythonClass] = Field(default_factory=list)
    functions: list[PythonFunction] = Field(
        default_factory=list
    )
    attributes: list[PythonAttribute] = Field(
        default_factory=list
    )

    documentation: str | None = None
