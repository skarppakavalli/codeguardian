from enum import StrEnum
from math import isfinite

from pydantic import Field, JsonValue, field_validator, model_validator

from .common import BaseSchema, Language, SourceLocation
from .repository import Repository, SourceFile


class CodeEntityKind(StrEnum):
    MODULE = "module"
    CLASS = "class"
    INTERFACE = "interface"
    ENUM = "enum"
    RECORD = "record"
    ANNOTATION = "annotation"
    FUNCTION = "function"
    METHOD = "method"
    CONSTRUCTOR = "constructor"
    FIELD = "field"
    ATTRIBUTE = "attribute"
    PARAMETER = "parameter"


class RelationshipKind(StrEnum):
    CALLS = "calls"
    IMPORTS = "imports"
    EXTENDS = "extends"
    IMPLEMENTS = "implements"
    REFERENCES = "references"
    CONTAINS = "contains"


class ResolutionStatus(StrEnum):
    NOT_ATTEMPTED = "not_attempted"
    DETECTED = "detected"
    RESOLVED = "resolved"
    UNRESOLVED = "unresolved"
    AMBIGUOUS = "ambiguous"
    EXTERNAL = "external"


class DiagnosticSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class CodeEntity(BaseSchema):
    id: str
    repository_id: str
    file_id: str
    language: Language
    kind: CodeEntityKind
    name: str
    qualified_name: str
    parent_id: str | None = None
    location: SourceLocation
    signature: str | None = None
    metadata: dict[str, JsonValue] = Field(default_factory=dict)

    @field_validator("metadata", mode="after")
    @classmethod
    def validate_metadata_finite_floats(
        cls, value: dict[str, JsonValue]
    ) -> dict[str, JsonValue]:
        def validate_value(current: JsonValue) -> None:
            if isinstance(current, float) and not isfinite(current):
                raise ValueError(
                    "metadata cannot contain non-finite floats"
                )
            if isinstance(current, dict):
                for nested in current.values():
                    validate_value(nested)
            elif isinstance(current, list):
                for nested in current:
                    validate_value(nested)

        validate_value(value)
        return value


class CodeRelationship(BaseSchema):
    id: str
    repository_id: str
    file_id: str
    source_entity_id: str
    target_entity_id: str | None = None
    target_reference: str | None = None
    kind: RelationshipKind
    resolution_status: ResolutionStatus
    location: SourceLocation
    evidence: dict[str, JsonValue] | None = None

    @model_validator(mode="after")
    def validate_target_for_resolution_status(self):
        requires_reference = {
            ResolutionStatus.UNRESOLVED,
            ResolutionStatus.AMBIGUOUS,
            ResolutionStatus.EXTERNAL,
        }

        if self.resolution_status == ResolutionStatus.RESOLVED:
            if self.target_entity_id is None:
                raise ValueError(
                    "resolved relationships require target_entity_id"
                )
        elif self.resolution_status in requires_reference:
            if self.target_reference is None:
                raise ValueError(
                    f"{self.resolution_status.value} relationships "
                    "require target_reference"
                )

        return self


class ExtractionDiagnostic(BaseSchema):
    file_id: str | None = None
    severity: DiagnosticSeverity
    code: str
    message: str
    location: SourceLocation | None = None


class ExtractionResult(BaseSchema):
    repository: Repository
    files: list[SourceFile] = Field(default_factory=list)
    entities: list[CodeEntity] = Field(default_factory=list)
    relationships: list[CodeRelationship] = Field(default_factory=list)
    diagnostics: list[ExtractionDiagnostic] = Field(default_factory=list)
