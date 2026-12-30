import re
import subprocess
from pathlib import Path, PurePosixPath

from core.models import (
    PatchFileChange,
    PatchValidationResult,
)

MAX_CHANGED_FILES = 2
MAX_CHANGED_LINES = 40
MAX_PATCH_BYTES = 64 * 1024

ALLOWED_SOURCE_DIRECTORY = "demo_app"

PROTECTED_DIRECTORIES = {
    "tests",
    "test",
    "auth",
    "authentication",
    "authorization",
    "security",
    "config",
    "settings",
    ".github",
    ".git",
}

PROTECTED_FILE_PATTERN = re.compile(
    r"(^|[_.-])"
    r"(auth|authentication|authorization|security|"
    r"settings|config|credentials|secrets|permissions)"
    r"([_.-]|$)",
    re.IGNORECASE,
)

DIFF_HEADER_PATTERN = re.compile(
    r"^diff --git a/([a-zA-Z0-9_./-]+) " r"b/([a-zA-Z0-9_./-]+)$"
)

INDEX_PATTERN = re.compile(r"^index [0-9a-f]+\.\.[0-9a-f]+ 100644$")

HUNK_PATTERN = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@")


def validate_file_path(
    file_path: str,
    project_root: Path,
) -> list[str]:
    violations = []

    path = PurePosixPath(file_path)
    parts = file_path.split("/")
    normalized_parts = {part.lower() for part in parts}

    if (
        path.is_absolute()
        or any(part in {"", ".", ".."} for part in parts)
        or "\\" in file_path
    ):
        return [f"Unsafe file path: {file_path}"]

    if normalized_parts & PROTECTED_DIRECTORIES:
        violations.append(f"Protected directory: {file_path}")

    filename = path.name.lower()

    if (
        filename.startswith(("test_", ".env"))
        or filename.endswith("_test.py")
        or filename == "conftest.py"
        or PROTECTED_FILE_PATTERN.search(filename)
    ):
        violations.append(f"Protected file: {file_path}")

    if parts[0] != ALLOWED_SOURCE_DIRECTORY:
        violations.append(f"File is outside allowed source directory: {file_path}")

    if path.suffix != ".py":
        violations.append(f"Only Python source changes are allowed: {file_path}")

    target = project_root / file_path

    if not target.resolve().is_relative_to(project_root):
        violations.append(f"File is outside project root: {file_path}")

    for parent in [target, *target.parents]:
        if parent == project_root:
            break

        if parent.is_symlink():
            violations.append(f"Symbolic links are not allowed: {file_path}")
            break

    if not target.is_file():
        violations.append(f"Target must be an existing file: {file_path}")

    return violations


def extract_patch_paths(patch: str) -> list[str]:
    paths = []

    for line in patch.split("\n"):
        if not line.startswith("diff --git "):
            continue

        match = DIFF_HEADER_PATTERN.fullmatch(line)

        if match is None:
            raise ValueError("Unsupported patch file header.")

        old_path, new_path = match.groups()

        if old_path != new_path:
            raise ValueError("File renaming is not allowed.")

        if old_path in paths:
            raise ValueError("Duplicate file sections are not allowed.")

        paths.append(old_path)

    if not paths:
        raise ValueError("No valid Git diff headers found.")

    return paths


def validate_patch_structure(
    patch: str,
    paths: list[str],
) -> None:
    sections = re.split(
        r"(?m)(?=^diff --git )",
        patch,
    )

    if sections[0].strip():
        raise ValueError("Unexpected content before patch.")

    if len(sections[1:]) != len(paths):
        raise ValueError("Invalid patch sections.")

    for section, path in zip(sections[1:], paths, strict=True):
        lines = section.split("\n")

        if len(lines) < 5:
            raise ValueError("Incomplete patch section.")

        if not INDEX_PATTERN.fullmatch(lines[1]):
            raise ValueError("Only existing regular file modifications are allowed.")

        if lines[2] != f"--- a/{path}":
            raise ValueError("Invalid original file path.")

        if lines[3] != f"+++ b/{path}":
            raise ValueError("Invalid modified file path.")

        if not HUNK_PATTERN.match(lines[4]):
            raise ValueError("Missing valid patch hunk.")

        for line in lines[4:]:
            if not line:
                continue

            if HUNK_PATTERN.match(line):
                continue

            if line.startswith((" ", "+", "-")):
                continue

            if line == "\\ No newline at end of file":
                continue

            raise ValueError("Unsupported patch content.")


def extract_patch_statistics(
    patch: str,
    project_root: Path,
) -> list[PatchFileChange]:
    result = subprocess.run(
        ["git", "apply", "--numstat", "-z", "-"],
        input=patch,
        capture_output=True,
        text=True,
        cwd=project_root,
        timeout=10,
        check=True,
    )

    changes = []

    for record in result.stdout.split("\0"):
        if not record:
            continue

        fields = record.split("\t", 2)

        if len(fields) != 3:
            raise ValueError("Invalid patch statistics.")

        added, deleted, file_path = fields

        if added == "-" or deleted == "-":
            raise ValueError("Binary file changes are not allowed.")

        changes.append(
            PatchFileChange(
                file_path=file_path,
                added_lines=int(added),
                deleted_lines=int(deleted),
            )
        )

    return changes


def validate_patch(
    patch: str,
    project_root: str | Path = ".",
) -> PatchValidationResult:
    root = Path(project_root).resolve()
    violations = []
    changes = []

    if not patch.strip():
        return PatchValidationResult(
            is_valid=False,
            violations=["Patch is empty."],
        )

    if len(patch.encode("utf-8")) > MAX_PATCH_BYTES:
        return PatchValidationResult(
            is_valid=False,
            violations=["Patch exceeds maximum allowed size."],
        )

    if "\0" in patch or "\r" in patch:
        return PatchValidationResult(
            is_valid=False,
            violations=["Unsupported patch characters."],
        )

    try:
        paths = extract_patch_paths(patch)

        validate_patch_structure(patch, paths)

        for path in paths:
            violations.extend(validate_file_path(path, root))

        if violations:
            return PatchValidationResult(
                is_valid=False,
                violations=violations,
            )

        changes = extract_patch_statistics(patch, root)

        if sorted(paths) != sorted(change.file_path for change in changes):
            violations.append("Patch headers and statistics do not match.")

    except (
        ValueError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:
        return PatchValidationResult(
            is_valid=False,
            violations=[f"Invalid patch: {exc}"],
        )

    if not changes:
        violations.append("No file changes detected.")

    if len(changes) > MAX_CHANGED_FILES:
        violations.append(f"Maximum {MAX_CHANGED_FILES} changed files allowed.")

    total_lines = sum(change.total_changed_lines for change in changes)

    if total_lines == 0:
        violations.append("No changed lines detected.")

    if total_lines > MAX_CHANGED_LINES:
        violations.append(f"Maximum {MAX_CHANGED_LINES} changed lines allowed.")

    return PatchValidationResult(
        is_valid=not violations,
        changed_files=changes,
        violations=violations,
    )
