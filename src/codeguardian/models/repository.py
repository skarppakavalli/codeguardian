from pydantic import Field

from .common import BaseSchema, Language, ParseError


class Repository(BaseSchema):
    id: str
    name: str
    root_path: str
    remote_url: str | None = None
    branch: str | None = None
    commit_hash: str | None = None


class SourceFile(BaseSchema):
    id: str
    repository_id: str
    relative_path: str
    language: Language
    content_hash: str | None = None
    parse_errors: list[ParseError] = Field(
        default_factory=list
    )
