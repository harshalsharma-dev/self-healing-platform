import re
import subprocess
import tarfile
from collections.abc import Iterator
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

COMMIT_PATTERN = re.compile(r"^[0-9a-fA-F]{7,40}$")

WORKSPACE_PATHS = (
    "demo_app",
    "requirements.txt",
    "pyproject.toml",
)

MAX_ARCHIVE_BYTES = 10 * 1024 * 1024


def resolve_commit(
    repository_path: Path,
    commit_sha: str,
) -> str:
    if not COMMIT_PATTERN.fullmatch(commit_sha):
        raise ValueError("Invalid Git commit SHA.")

    result = subprocess.run(
        [
            "git",
            "rev-parse",
            "--verify",
            f"{commit_sha}^{{commit}}",
        ],
        cwd=repository_path,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )

    return result.stdout.strip()


def export_commit(
    repository_path: Path,
    commit_sha: str,
    workspace_path: Path,
) -> None:
    result = subprocess.run(
        [
            "git",
            "archive",
            "--format=tar",
            commit_sha,
            "--",
            *WORKSPACE_PATHS,
        ],
        cwd=repository_path,
        capture_output=True,
        timeout=30,
        check=True,
    )

    if len(result.stdout) > MAX_ARCHIVE_BYTES:
        raise ValueError("Git archive exceeds maximum allowed size.")

    with tarfile.open(
        fileobj=BytesIO(result.stdout),
        mode="r:",
    ) as archive:
        members = archive.getmembers()

        for member in members:
            if not (member.isfile() or member.isdir()):
                raise ValueError(f"Unsupported archive entry: {member.name}")

            target = (workspace_path / member.name).resolve()

            if not target.is_relative_to(workspace_path):
                raise ValueError(f"Unsafe archive path: {member.name}")

        archive.extractall(
            path=workspace_path,
            members=members,
            filter="data",
        )


@contextmanager
def create_workspace(
    repository_path: str | Path,
    commit_sha: str,
) -> Iterator[Path]:
    repository = Path(repository_path).resolve()

    if not repository.is_dir():
        raise ValueError("Repository directory does not exist.")

    resolved_commit = resolve_commit(
        repository,
        commit_sha,
    )

    with TemporaryDirectory(prefix="self-healing-") as directory:
        workspace = Path(directory).resolve()

        export_commit(
            repository,
            resolved_commit,
            workspace,
        )

        yield workspace
