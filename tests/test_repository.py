from codeguardian.models.common import Language
from codeguardian.models.repository import (
    Repository,
    SourceFile,
)


def test_repository_and_source_file():
    repository = Repository(
        id="repo-001",
        name="spring-petclinic",
        root_path="datasets/spring-petclinic",
    )

    source_file = SourceFile(
        id="file-001",
        repository_id=repository.id,
        relative_path="src/main/java/Owner.java",
        language=Language.JAVA,
    )

    assert source_file.repository_id == repository.id
    assert source_file.language == Language.JAVA
    assert source_file.parse_errors == []
