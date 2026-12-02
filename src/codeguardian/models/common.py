from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BaseSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Language(StrEnum):
    JAVA = "java"
    PYTHON = "python"


class SourceLocation(BaseSchema):
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    start_column: int | None = Field(default=None, ge=0)
    end_column: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_range(self):
        if self.end_line < self.start_line:
            raise ValueError(
                "end_line cannot precede start_line"
            )

        if (
            self.start_line == self.end_line
            and self.start_column is not None
            and self.end_column is not None
            and self.end_column < self.start_column
        ):
            raise ValueError(
                "end_column cannot precede start_column"
            )

        return self


class Parameter(BaseSchema):
    name: str
    type_annotation: str | None = None
    default_value: str | None = None
    kind: str | None = None
    location: SourceLocation | None = None


class ImportInfo(BaseSchema):
    module: str
    name: str | None = None
    alias: str | None = None
    is_wildcard: bool = False
    is_static: bool = False
    relative_level: int = Field(default=0, ge=0)
    location: SourceLocation


class ParseError(BaseSchema):
    message: str
    location: SourceLocation | None = None
    node_type: str | None = None


class CallSite(BaseSchema):
    name: str | None = None
    receiver: str | None = None
    arguments: list[str] = Field(default_factory=list)
    expression: str
    location: SourceLocation
