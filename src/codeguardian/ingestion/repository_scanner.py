import hashlib
import os
import subprocess
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from codeguardian.models.common import Language
from codeguardian.models.repository import Repository, SourceFile


class RepositoryScanner:

    SUPPORTED_EXTENSIONS = {
        ".java": Language.JAVA,
        ".py": Language.PYTHON,
    }

    IGNORED_DIRECTORIES = {
        ".git",
        ".idea",
        ".vscode",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "node_modules",
        "target",
        "build",
        "dist",
    }

    def __init__(self, root_path: str | Path):
        self.root_path = Path(root_path).resolve() # Converts the input into a Path object and resolves it to an absolute path (absolute path means FULL Path)

        if not self.root_path.is_dir(): # if nonexistent path or a file instead of a directory
            raise ValueError(
                f"Invalid repository path: {self.root_path}"
            )

    def _git_value(self, *args: str) -> str | None:
        try:
            result = subprocess.run(
                ["git", "-C", str(self.root_path), *args],
                capture_output=True,
                text=True,
                check=True,
                timeout=5,
            )

            return result.stdout.strip() or None

        except (
            OSError,
            subprocess.SubprocessError,
        ):
            return None

    def get_repository(self) -> Repository:
        repository_id = str(
            uuid5(
                NAMESPACE_URL,
                self.root_path.as_uri(),
            )
        )

        return Repository(
            id=repository_id,
            name=self.root_path.name,
            root_path=str(self.root_path),
            remote_url=self._git_value(
                "config", "--get", "remote.origin.url"
            ),
            branch=self._git_value(
                "branch", "--show-current"
            ),
            commit_hash=self._git_value(
                "rev-parse", "HEAD"
            ),
        )

    @staticmethod
    def calculate_content_hash(path: Path) -> str:
        return hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

    def scan(self) -> list[SourceFile]:
        repository = self.get_repository()
        source_files: list[SourceFile] = []

        for directory, dirs, files in os.walk(
            self.root_path,
            followlinks=False,
        ):
            current_path = Path(directory)

            dirs[:] = sorted(
                name
                for name in dirs
                if name not in self.IGNORED_DIRECTORIES
                and not (current_path / name).is_symlink()
            )

            for filename in sorted(files):
                path = current_path / filename

                if path.is_symlink():
                    continue

                language = self.SUPPORTED_EXTENSIONS.get(
                    path.suffix.lower()
                )

                if language is None:
                    continue

                relative_path = path.relative_to(
                    self.root_path
                ).as_posix()

                file_id = str(
                    uuid5(
                        NAMESPACE_URL,
                        f"{repository.id}/{relative_path}",
                    )
                )

                source_files.append(
                    SourceFile(
                        id=file_id,
                        repository_id=repository.id,
                        relative_path=relative_path,
                        language=language,
                        content_hash=self.calculate_content_hash(
                            path
                        ),
                    )
                )

        return source_files
