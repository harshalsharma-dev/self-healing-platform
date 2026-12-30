import subprocess
from pathlib import Path

import pytest

from sandbox.workspace import create_workspace, resolve_commit

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FAILING_COMMIT = "3779efb"
CORRECT_COMMIT = "8719a85"


def test_resolve_commit():
    commit = resolve_commit(PROJECT_ROOT, FAILING_COMMIT)

    assert len(commit) == 40
    assert commit.startswith(FAILING_COMMIT)


def test_create_workspace():
    with create_workspace(PROJECT_ROOT, FAILING_COMMIT) as workspace:
        assert workspace.exists()
        assert (workspace / "demo_app/pricing.py").is_file()
        assert (workspace / "requirements.txt").is_file()
        assert (workspace / "pyproject.toml").is_file()


def test_export_failing_commit():
    with create_workspace(PROJECT_ROOT, FAILING_COMMIT) as workspace:
        source = (workspace / "demo_app/pricing.py").read_text()

        assert "subtotal + discount_amount" in source


def test_export_correct_commit():
    with create_workspace(PROJECT_ROOT, CORRECT_COMMIT) as workspace:
        source = (workspace / "demo_app/pricing.py").read_text()

        assert "subtotal - discount_amount" in source


def test_exclude_unnecessary_files():
    with create_workspace(PROJECT_ROOT, FAILING_COMMIT) as workspace:
        for filename in [
            ".git",
            ".venv",
            ".env",
            ".github",
            "core",
        ]:
            assert not (workspace / filename).exists()


def test_workspace_cleanup():
    with create_workspace(PROJECT_ROOT, FAILING_COMMIT) as workspace:
        assert workspace.exists()

    assert not workspace.exists()


def test_cleanup_after_exception():
    with (
        pytest.raises(RuntimeError),
        create_workspace(PROJECT_ROOT, FAILING_COMMIT) as workspace,
    ):
        raise RuntimeError("Simulated failure")

    assert not workspace.exists()


@pytest.mark.parametrize(
    "commit",
    ["invalid-commit", "../main", "--help"],
)
def test_reject_invalid_commit(commit):
    with (
        pytest.raises(ValueError, match="Invalid Git"),
        create_workspace(PROJECT_ROOT, commit),
    ):
        pytest.fail("Invalid commit accepted")


def test_reject_nonexistent_commit():
    with (
        pytest.raises(subprocess.CalledProcessError),
        create_workspace(PROJECT_ROOT, "0000000"),
    ):
        pytest.fail("Unknown commit accepted")


def test_reject_missing_repository(tmp_path):
    with (
        pytest.raises(ValueError),
        create_workspace(tmp_path / "missing", FAILING_COMMIT),
    ):
        pytest.fail("Missing repository accepted")
