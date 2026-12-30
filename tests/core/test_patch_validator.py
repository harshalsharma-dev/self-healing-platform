from pathlib import Path

import pytest

from core.patch_validator import validate_patch

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def create_patch(
    file_path: str,
    added_lines: int = 1,
    deleted_lines: int = 1,
) -> str:
    lines = [
        f"diff --git a/{file_path} b/{file_path}",
        "index 1234567..7654321 100644",
        f"--- a/{file_path}",
        f"+++ b/{file_path}",
        f"@@ -1,{deleted_lines} +1,{added_lines} @@",
    ]

    lines.extend(f"-old_value_{i} = {i}" for i in range(deleted_lines))

    lines.extend(f"+new_value_{i} = {i}" for i in range(added_lines))

    return "\n".join(lines) + "\n"


@pytest.fixture
def source_project(tmp_path):
    source_directory = tmp_path / "demo_app"
    source_directory.mkdir()

    for filename in [
        "pricing.py",
        "orders.py",
        "models.py",
        "auth.py",
        "settings.py",
    ]:
        (source_directory / filename).write_text(
            "old_value_0 = 0\n",
            encoding="utf-8",
        )

    return tmp_path


def test_accept_valid_patch(source_project):
    patch = create_patch("demo_app/pricing.py")

    result = validate_patch(patch, source_project)

    assert result.is_valid is True
    assert result.total_files == 1
    assert result.total_changed_lines == 2
    assert result.violations == []


def test_accept_two_changed_files(source_project):
    patch = create_patch("demo_app/pricing.py") + create_patch("demo_app/orders.py")

    result = validate_patch(patch, source_project)

    assert result.is_valid is True
    assert result.total_files == 2


def test_reject_more_than_two_files(source_project):
    patch = (
        create_patch("demo_app/pricing.py")
        + create_patch("demo_app/orders.py")
        + create_patch("demo_app/models.py")
    )

    result = validate_patch(patch, source_project)

    assert result.is_valid is False
    assert result.total_files == 3

    assert any("Maximum 2" in violation for violation in result.violations)


def test_accept_maximum_changed_lines(source_project):
    patch = create_patch(
        "demo_app/pricing.py",
        added_lines=20,
        deleted_lines=20,
    )

    result = validate_patch(patch, source_project)

    assert result.is_valid is True
    assert result.total_changed_lines == 40


def test_reject_excessive_changed_lines(source_project):
    patch = create_patch(
        "demo_app/pricing.py",
        added_lines=21,
        deleted_lines=20,
    )

    result = validate_patch(patch, source_project)

    assert result.is_valid is False
    assert result.total_changed_lines == 41

    assert any("Maximum 40" in violation for violation in result.violations)


@pytest.mark.parametrize(
    "file_path",
    [
        "demo_app/tests/test_pricing.py",
        "demo_app/auth.py",
        "demo_app/settings.py",
        ".env",
        ".github/workflows/ci.yml",
        "core/patch_validator.py",
        "../outside.py",
        "demo_app/../outside.py",
        "demo_app/test_orders.py",
        "demo_app/conftest.py",
    ],
)
def test_reject_protected_paths(source_project, file_path):
    target = source_project / file_path

    if ".." not in Path(file_path).parts and not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "old_value_0 = 0\n",
            encoding="utf-8",
        )

    patch = create_patch(file_path)

    result = validate_patch(patch, source_project)

    assert result.is_valid is False
    assert result.violations


def test_reject_missing_target(source_project):
    patch = create_patch("demo_app/missing.py")

    result = validate_patch(patch, source_project)

    assert result.is_valid is False

    assert any("existing file" in violation for violation in result.violations)


def test_reject_non_python_file(source_project):
    target = source_project / "demo_app/readme.txt"
    target.write_text("sample", encoding="utf-8")

    patch = create_patch("demo_app/readme.txt")

    result = validate_patch(patch, source_project)

    assert result.is_valid is False


def test_reject_symbolic_link(source_project):
    target = source_project / "demo_app/pricing.py"
    link = source_project / "demo_app/linked.py"

    link.symlink_to(target)

    patch = create_patch("demo_app/linked.py")

    result = validate_patch(patch, source_project)

    assert result.is_valid is False

    assert any("Symbolic links" in violation for violation in result.violations)


@pytest.mark.parametrize(
    "patch",
    [
        "",
        "Invalid patch content",
        "diff --git a/demo_app/pricing.py",
        "x" * (64 * 1024 + 1),
        "Invalid\0patch",
    ],
)
def test_reject_invalid_patch(source_project, patch):
    result = validate_patch(patch, source_project)

    assert result.is_valid is False
    assert result.violations


def test_reject_duplicate_file_sections(source_project):
    patch = create_patch("demo_app/pricing.py") * 2

    result = validate_patch(patch, source_project)

    assert result.is_valid is False


def test_reject_file_rename(source_project):
    patch = create_patch("demo_app/pricing.py")

    patch = patch.replace(
        "b/demo_app/pricing.py",
        "b/demo_app/renamed.py",
    )

    result = validate_patch(patch, source_project)

    assert result.is_valid is False


def test_reject_mismatched_file_header(source_project):
    patch = create_patch("demo_app/pricing.py")

    patch = patch.replace(
        "+++ b/demo_app/pricing.py",
        "+++ b/demo_app/auth.py",
    )

    result = validate_patch(patch, source_project)

    assert result.is_valid is False


def test_reject_file_mode_change(source_project):
    patch = create_patch("demo_app/pricing.py")
    patch = patch.replace("100644", "100755")

    result = validate_patch(patch, source_project)

    assert result.is_valid is False


def test_reject_file_creation(source_project):
    patch = create_patch("demo_app/new_file.py")

    patch = patch.replace(
        "index 1234567..7654321 100644",
        "new file mode 100644",
    )

    result = validate_patch(patch, source_project)

    assert result.is_valid is False


def test_reject_file_deletion(source_project):
    patch = create_patch("demo_app/pricing.py")

    patch = patch.replace(
        "index 1234567..7654321 100644",
        "deleted file mode 100644",
    )

    result = validate_patch(patch, source_project)

    assert result.is_valid is False


def test_validation_does_not_modify_source(source_project):
    target = source_project / "demo_app/pricing.py"
    original_content = target.read_bytes()

    patch = create_patch("demo_app/pricing.py")

    result = validate_patch(patch, source_project)

    assert result.is_valid is True
    assert target.read_bytes() == original_content
