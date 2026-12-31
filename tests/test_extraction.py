import pytest
from math import inf, nan
from pydantic import ValidationError

from codeguardian.models.common import Language, SourceLocation
from codeguardian.models.extraction import (
    CodeEntity,
    CodeEntityKind,
    CodeRelationship,
    DiagnosticSeverity,
    ExtractionDiagnostic,
    ExtractionResult,
    RelationshipKind,
    ResolutionStatus,
)
from codeguardian.models.repository import Repository, SourceFile


LOCATION = SourceLocation(start_line=1, end_line=2)


def test_code_entity_valid_construction_and_metadata():
    entity = CodeEntity(
        id="entity-001",
        repository_id="repo-001",
        file_id="file-001",
        language=Language.PYTHON,
        kind=CodeEntityKind.FUNCTION,
        name="calculate",
        qualified_name="utils.calculate",
        location=LOCATION,
        signature="calculate(value: int) -> int",
        metadata={"decorators": ["staticmethod"], "async": False},
    )

    assert entity.kind == CodeEntityKind.FUNCTION
    assert entity.parent_id is None
    assert entity.metadata["async"] is False


def test_relationship_and_diagnostic_optional_fields():
    relationship = CodeRelationship(
        id="relationship-001",
        repository_id="repo-001",
        file_id="file-001",
        source_entity_id="entity-001",
        target_reference="other.calculate",
        kind=RelationshipKind.CALLS,
        resolution_status=ResolutionStatus.UNRESOLVED,
        location=LOCATION,
    )
    diagnostic = ExtractionDiagnostic(
        severity=DiagnosticSeverity.WARNING,
        code="PARSE_RECOVERED",
        message="Recovered from a syntax error",
    )

    assert relationship.target_entity_id is None
    assert relationship.evidence is None
    assert diagnostic.file_id is None
    assert diagnostic.location is None


def test_extraction_result_requires_repository():
    repository = Repository(
        id="repo-001", name="example", root_path="/tmp/example"
    )
    result = ExtractionResult(repository=repository)

    assert result.repository.id == "repo-001"
    assert result.files == []
    assert result.entities == []

    with pytest.raises(ValidationError):
        ExtractionResult.model_validate({})


def test_enum_fields_reject_unknown_values():
    with pytest.raises(ValidationError):
        CodeEntity(
            id="entity-001",
            repository_id="repo-001",
            file_id="file-001",
            language=Language.JAVA,
            kind="unknown",
            name="Thing",
            qualified_name="Thing",
            location=LOCATION,
        )


def test_metadata_must_be_json_compatible():
    entity = CodeEntity(
        id="entity-001",
        repository_id="repo-001",
        file_id="file-001",
        language=Language.JAVA,
        kind=CodeEntityKind.CLASS,
        name="Thing",
        qualified_name="Thing",
        location=LOCATION,
        metadata={"nested": {"values": [1, "two", None]}},
    )
    assert entity.metadata["nested"] == {"values": [1, "two", None]}

    with pytest.raises(ValidationError):
        CodeEntity(
            id="entity-002",
            repository_id="repo-001",
            file_id="file-001",
            language=Language.JAVA,
            kind=CodeEntityKind.CLASS,
            name="Thing",
            qualified_name="Thing",
            location=LOCATION,
            metadata={"invalid": object()},
        )


def test_metadata_accepts_finite_floats():
    entity = CodeEntity(
        id="entity-finite",
        repository_id="repo-001",
        file_id="file-001",
        language=Language.JAVA,
        kind=CodeEntityKind.CLASS,
        name="Thing",
        qualified_name="Thing",
        location=LOCATION,
        metadata={"value": 1.25, "nested": [0.0, {"other": -3.5}]},
    )

    assert entity.metadata["value"] == 1.25


@pytest.mark.parametrize("non_finite", [nan, inf, -inf])
def test_metadata_rejects_non_finite_floats_recursively(non_finite):
    with pytest.raises(ValidationError, match="non-finite"):
        CodeEntity(
            id="entity-non-finite",
            repository_id="repo-001",
            file_id="file-001",
            language=Language.JAVA,
            kind=CodeEntityKind.CLASS,
            name="Thing",
            qualified_name="Thing",
            location=LOCATION,
            metadata={"nested": [{"value": non_finite}]},
        )


def _relationship_kwargs(status, **targets):
    return {
        "id": "relationship-status",
        "repository_id": "repo-001",
        "file_id": "file-001",
        "source_entity_id": "entity-001",
        "kind": RelationshipKind.CALLS,
        "resolution_status": status,
        "location": LOCATION,
        **targets,
    }


@pytest.mark.parametrize(
    "status, targets",
    [
        (ResolutionStatus.RESOLVED, {"target_entity_id": "entity-002"}),
        (ResolutionStatus.UNRESOLVED, {"target_reference": "other.call"}),
        (ResolutionStatus.AMBIGUOUS, {"target_reference": "other.call"}),
        (ResolutionStatus.EXTERNAL, {"target_reference": "library.call"}),
        (ResolutionStatus.NOT_ATTEMPTED, {}),
        (ResolutionStatus.DETECTED, {}),
    ],
)
def test_relationship_resolution_status_valid_targets(status, targets):
    relationship = CodeRelationship(
        **_relationship_kwargs(status, **targets)
    )

    assert relationship.resolution_status == status


@pytest.mark.parametrize(
    "status",
    [
        ResolutionStatus.RESOLVED,
        ResolutionStatus.UNRESOLVED,
        ResolutionStatus.AMBIGUOUS,
        ResolutionStatus.EXTERNAL,
    ],
)
def test_relationship_resolution_status_requires_target(status):
    with pytest.raises(ValidationError):
        CodeRelationship(**_relationship_kwargs(status))


def test_extraction_result_accepts_source_files():
    repository = Repository(
        id="repo-001", name="example", root_path="/tmp/example"
    )
    source_file = SourceFile(
        id="file-001",
        repository_id=repository.id,
        relative_path="main.py",
        language=Language.PYTHON,
    )

    result = ExtractionResult(repository=repository, files=[source_file])

    assert result.files[0].id == "file-001"
