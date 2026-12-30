import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from core.models import SandboxTestResult
from core.models import TestSummary as Summary
from core.repair_workflow import execute_repair, snapshot_files

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FAILING_COMMIT = "3779efb"


@pytest.fixture
def valid_patch():
    result = subprocess.run(
        [
            "git",
            "diff",
            "3779efb",
            "8719a85",
            "--",
            "demo_app/pricing.py",
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )

    return result.stdout


def make_test_result(
    passed,
    failed,
    exit_code,
    execution_error=None,
    timed_out=False,
):
    return SandboxTestResult(
        exit_code=exit_code,
        duration_seconds=0.1,
        output="Simulated test output",
        summary=Summary(
            total=passed + failed,
            passed=passed,
            failed=failed,
        ),
        execution_error=execution_error,
        timed_out=timed_out,
    )


@pytest.fixture
def baseline_failure():
    return make_test_result(8, 2, 1)


@pytest.fixture
def successful_tests():
    return make_test_result(10, 0, 0)


def test_successful_repair(
    monkeypatch,
    valid_patch,
    baseline_failure,
    successful_tests,
):
    runner = Mock(
        side_effect=[
            baseline_failure,
            successful_tests,
        ]
    )

    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        runner,
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        valid_patch,
    )

    assert result.success
    assert result.patch_applied
    assert result.error is None
    assert result.validation.is_valid
    assert result.validation.total_files == 1
    assert result.baseline.summary.failed == 2
    assert result.post_patch.summary.passed == 10
    assert runner.call_count == 2


def test_invalid_patch_rejected(monkeypatch, baseline_failure):
    runner = Mock(return_value=baseline_failure)

    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        runner,
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        "Invalid patch",
    )

    assert not result.success
    assert not result.patch_applied
    assert result.post_patch is None
    assert result.error == "Patch safety validation failed."

    runner.assert_called_once()


def test_baseline_failure_not_reproduced(monkeypatch, valid_patch, successful_tests):
    runner = Mock(return_value=successful_tests)

    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        runner,
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        valid_patch,
    )

    assert not result.success
    assert not result.patch_applied
    assert result.validation is None
    assert result.post_patch is None

    runner.assert_called_once()


def test_baseline_execution_error(monkeypatch, valid_patch):
    runner = Mock(
        return_value=make_test_result(
            0,
            0,
            125,
            execution_error="Docker unavailable",
        )
    )

    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        runner,
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        valid_patch,
    )

    assert not result.success
    assert not result.patch_applied
    assert result.validation is None


def test_baseline_timeout(monkeypatch, valid_patch):
    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        Mock(return_value=make_test_result(0, 0, None, timed_out=True)),
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        valid_patch,
    )

    assert not result.success
    assert not result.patch_applied
    assert result.baseline.timed_out


def test_post_patch_tests_fail(monkeypatch, valid_patch, baseline_failure):
    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        Mock(
            side_effect=[
                baseline_failure,
                make_test_result(9, 1, 1),
            ]
        ),
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        valid_patch,
    )

    assert not result.success
    assert result.patch_applied
    assert result.post_patch.summary.failed == 1
    assert result.error == ("Post-patch test verification failed.")


def test_reject_reduced_test_count(monkeypatch, valid_patch, baseline_failure):
    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        Mock(
            side_effect=[
                baseline_failure,
                make_test_result(8, 0, 0),
            ]
        ),
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        valid_patch,
    )

    assert not result.success
    assert result.patch_applied
    assert result.post_patch.success


def test_patch_not_applicable(monkeypatch, valid_patch, baseline_failure):
    invalid_context_patch = valid_patch.replace(
        "subtotal + discount_amount",
        "subtotal * discount_amount",
    )

    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        Mock(return_value=baseline_failure),
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        invalid_context_patch,
    )

    assert not result.success
    assert result.validation.is_valid
    assert not result.patch_applied
    assert result.post_patch is None
    assert "Repair execution failed" in result.error


def test_unexpected_file_changes(monkeypatch, valid_patch, baseline_failure):
    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        Mock(return_value=baseline_failure),
    )

    monkeypatch.setattr(
        "core.repair_workflow.snapshot_files",
        Mock(
            side_effect=[
                {
                    "demo_app/pricing.py": "old",
                    "demo_app/orders.py": "original",
                },
                {
                    "demo_app/pricing.py": "new",
                    "demo_app/orders.py": "modified",
                },
            ]
        ),
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        valid_patch,
    )

    assert not result.success
    assert result.patch_applied
    assert result.post_patch is None
    assert "Actual file changes" in result.error


def test_unexpected_file_creation(monkeypatch, valid_patch, baseline_failure):
    monkeypatch.setattr(
        "core.repair_workflow.run_tests",
        Mock(return_value=baseline_failure),
    )

    monkeypatch.setattr(
        "core.repair_workflow.snapshot_files",
        Mock(
            side_effect=[
                {"demo_app/pricing.py": "old"},
                {
                    "demo_app/pricing.py": "new",
                    "unexpected.py": "created",
                },
            ]
        ),
    )

    result = execute_repair(
        PROJECT_ROOT,
        FAILING_COMMIT,
        valid_patch,
    )

    assert not result.success
    assert result.post_patch is None
    assert "Unexpected file creation" in result.error


def test_invalid_commit(valid_patch):
    result = execute_repair(
        PROJECT_ROOT,
        "invalid-commit",
        valid_patch,
    )

    assert not result.success
    assert not result.patch_applied
    assert result.baseline is None
    assert result.error is not None


def test_snapshot_detects_content_change(tmp_path):
    source = tmp_path / "pricing.py"

    source.write_text("value = 100", encoding="utf-8")
    before = snapshot_files(tmp_path)

    source.write_text("value = 200", encoding="utf-8")
    after = snapshot_files(tmp_path)

    assert before.keys() == after.keys()
    assert before["pricing.py"] != after["pricing.py"]


def test_snapshot_unchanged_file(tmp_path):
    source = tmp_path / "pricing.py"
    source.write_text("value = 100", encoding="utf-8")

    assert snapshot_files(tmp_path) == snapshot_files(tmp_path)


def test_snapshot_rejects_symbolic_link(tmp_path):
    source = tmp_path / "pricing.py"
    source.write_text("value = 100", encoding="utf-8")

    link = tmp_path / "linked.py"
    link.symlink_to(source)

    with pytest.raises(ValueError, match="symbolic link"):
        snapshot_files(tmp_path)
