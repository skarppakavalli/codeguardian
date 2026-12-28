import pytest

from codeguardian.ingestion.repository_scanner import (
    RepositoryScanner,
)
from codeguardian.models.common import Language


def test_scan_supported_files(tmp_path):
    (tmp_path / "Owner.java").write_text(
        "class Owner {}",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )

    (tmp_path / "README.md").write_text(
        "# Example",
        encoding="utf-8",
    )

    scanner = RepositoryScanner(tmp_path)
    files = scanner.scan()

    assert len(files) == 2

    languages = {
        file.relative_path: file.language
        for file in files
    }

    assert languages["Owner.java"] == Language.JAVA
    assert languages["main.py"] == Language.PYTHON


def test_ignore_directories(tmp_path):
    ignored = tmp_path / ".venv"
    ignored.mkdir()

    (ignored / "dependency.py").write_text(
        "pass",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "pass",
        encoding="utf-8",
    )

    files = RepositoryScanner(tmp_path).scan()

    assert len(files) == 1
    assert files[0].relative_path == "main.py"


def test_stable_file_identity(tmp_path):
    path = tmp_path / "main.py"
    path.write_text("x = 1", encoding="utf-8")

    scanner = RepositoryScanner(tmp_path)

    first = scanner.scan()[0]
    second = scanner.scan()[0]

    assert first.id == second.id
    assert first.content_hash == second.content_hash


def test_modified_file_hash(tmp_path):
    path = tmp_path / "main.py"
    path.write_text("x = 1", encoding="utf-8")

    scanner = RepositoryScanner(tmp_path)
    first = scanner.scan()[0]

    path.write_text("x = 2", encoding="utf-8")

    second = scanner.scan()[0]

    assert first.id == second.id
    assert first.content_hash != second.content_hash


def test_nested_relative_path(tmp_path):
    directory = tmp_path / "src" / "main"
    directory.mkdir(parents=True)

    (directory / "Owner.java").write_text(
        "class Owner {}",
        encoding="utf-8",
    )

    files = RepositoryScanner(tmp_path).scan()

    assert files[0].relative_path == "src/main/Owner.java"


def test_invalid_repository_path(tmp_path):
    with pytest.raises(ValueError):
        RepositoryScanner(tmp_path / "missing")
