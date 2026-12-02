import pytest
from pydantic import ValidationError

from codeguardian.models.common import (
    CallSite,
    ImportInfo,
    SourceLocation,
)


def test_source_location():
    location = SourceLocation(
        start_line=1,
        end_line=10,
    )

    assert location.start_line == 1
    assert location.end_line == 10


def test_invalid_source_location():
    with pytest.raises(ValidationError):
        SourceLocation(
            start_line=10,
            end_line=5,
        )


def test_invalid_column_range():
    with pytest.raises(ValidationError):
        SourceLocation(
            start_line=1,
            end_line=1,
            start_column=10,
            end_column=5,
        )


def test_python_relative_import():
    imported = ImportInfo(
        module="utils",
        name="helper",
        relative_level=2,
        location=SourceLocation(
            start_line=1,
            end_line=1,
        ),
    )

    assert imported.relative_level == 2
    assert imported.name == "helper"


def test_call_site():
    call = CallSite(
        name="findById",
        receiver="repository",
        arguments=["id"],
        expression="repository.findById(id)",
        location=SourceLocation(
            start_line=5,
            end_line=5,
        ),
    )

    assert call.receiver == "repository"
    assert call.arguments == ["id"]


def test_independent_default_lists():
    location = SourceLocation(
        start_line=1,
        end_line=1,
    )

    first = CallSite(
        name="first",
        expression="first()",
        location=location,
    )

    second = CallSite(
        name="second",
        expression="second()",
        location=location,
    )

    first.arguments.append("value")

    assert second.arguments == []
