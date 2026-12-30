import subprocess
from unittest.mock import Mock

import pytest

from sandbox.runner import (
    build_docker_command,
    prepare_workspace_permissions,
    run_tests,
)

PASS_OUTPUT = """
collected 10 items
==================== 10 passed in 0.10s ====================
"""

FAIL_OUTPUT = """
collected 10 items
================ 2 failed, 8 passed in 0.14s ================
"""


@pytest.fixture
def workspace(tmp_path):
    tests_directory = tmp_path / "demo_app/tests"
    tests_directory.mkdir(parents=True)

    return tmp_path


@pytest.fixture
def mock_cleanup(monkeypatch):
    cleanup = Mock()

    monkeypatch.setattr(
        "sandbox.runner.cleanup_container",
        cleanup,
    )

    return cleanup


def test_build_docker_command(workspace):
    command = build_docker_command(workspace, "test-sandbox")

    assert command[:2] == ["docker", "run"]
    assert "test-sandbox" in command
    assert "self-healing-sandbox:0.1" in command
    assert "pytest" in command


def test_docker_security_flags(workspace):
    command = build_docker_command(workspace, "test-sandbox")

    expected_flags = [
        "--rm",
        "--pull=never",
        "--network",
        "none",
        "--cpus=1.0",
        "--memory=512m",
        "--memory-swap=512m",
        "--pids-limit=128",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges:true",
        "--read-only",
        "--user=10001:10001",
    ]

    for flag in expected_flags:
        assert flag in command


def test_readonly_workspace_mount(workspace):
    command = build_docker_command(workspace, "test-sandbox")

    assert (f"type=bind,source={workspace},target=/workspace,readonly") in command


def test_successful_execution(workspace, monkeypatch, mock_cleanup):
    monkeypatch.setattr(
        "sandbox.runner.subprocess.run",
        Mock(
            return_value=subprocess.CompletedProcess(
                args=[],
                returncode=0,
                stdout=PASS_OUTPUT,
            )
        ),
    )

    result = run_tests(workspace)

    assert result.success is True
    assert result.exit_code == 0
    assert result.summary.total == 10
    assert result.summary.passed == 10
    assert result.execution_error is None

    mock_cleanup.assert_called_once()


def test_failed_test_execution(workspace, monkeypatch, mock_cleanup):
    monkeypatch.setattr(
        "sandbox.runner.subprocess.run",
        Mock(
            return_value=subprocess.CompletedProcess(
                args=[],
                returncode=1,
                stdout=FAIL_OUTPUT,
            )
        ),
    )

    result = run_tests(workspace)

    assert result.success is False
    assert result.exit_code == 1
    assert result.summary.passed == 8
    assert result.summary.failed == 2
    assert result.execution_error is None

    mock_cleanup.assert_called_once()


@pytest.mark.parametrize("exit_code", [125, 126, 127])
def test_docker_execution_error(workspace, monkeypatch, mock_cleanup, exit_code):
    monkeypatch.setattr(
        "sandbox.runner.subprocess.run",
        Mock(
            return_value=subprocess.CompletedProcess(
                args=[],
                returncode=exit_code,
                stdout="Docker execution error",
            )
        ),
    )

    result = run_tests(workspace)

    assert result.success is False
    assert result.execution_error is not None

    mock_cleanup.assert_called_once()


def test_execution_timeout(workspace, monkeypatch, mock_cleanup):
    monkeypatch.setattr(
        "sandbox.runner.subprocess.run",
        Mock(
            side_effect=subprocess.TimeoutExpired(
                cmd=["docker", "run"],
                timeout=1,
                output=b"Partial test output",
            )
        ),
    )

    result = run_tests(workspace, timeout_seconds=1)

    assert result.timed_out is True
    assert result.success is False
    assert result.exit_code is None
    assert result.output == "Partial test output"
    assert result.execution_error is not None

    mock_cleanup.assert_called_once()


def test_missing_docker_command(workspace, monkeypatch, mock_cleanup):
    monkeypatch.setattr(
        "sandbox.runner.subprocess.run",
        Mock(side_effect=FileNotFoundError("Docker not found")),
    )

    result = run_tests(workspace)

    assert result.success is False
    assert result.execution_error is not None

    mock_cleanup.assert_called_once()


def test_cleanup_failure(workspace, monkeypatch):
    monkeypatch.setattr(
        "sandbox.runner.subprocess.run",
        Mock(
            return_value=subprocess.CompletedProcess(
                args=[],
                returncode=0,
                stdout=PASS_OUTPUT,
            )
        ),
    )

    monkeypatch.setattr(
        "sandbox.runner.cleanup_container",
        Mock(side_effect=OSError("Cleanup failed")),
    )

    result = run_tests(workspace)

    assert result.success is False
    assert "Container cleanup failed" in result.execution_error


def test_reject_missing_workspace(tmp_path):
    with pytest.raises(ValueError):
        run_tests(tmp_path / "missing")


def test_reject_missing_test_directory(tmp_path):
    with pytest.raises(ValueError):
        run_tests(tmp_path)


@pytest.mark.parametrize("timeout", [0, -1])
def test_reject_invalid_timeout(workspace, timeout):
    with pytest.raises(ValueError):
        run_tests(workspace, timeout_seconds=timeout)


def test_prepare_workspace_permissions(workspace):
    source = workspace / "demo_app/pricing.py"
    source.write_text("value = 100", encoding="utf-8")

    prepare_workspace_permissions(workspace)

    assert workspace.stat().st_mode & 0o777 == 0o755
    assert source.stat().st_mode & 0o777 == 0o644


def test_reject_symbolic_link(workspace):
    target = workspace / "demo_app/pricing.py"
    target.write_text("value = 100", encoding="utf-8")

    link = workspace / "demo_app/linked.py"
    link.symlink_to(target)

    with pytest.raises(ValueError, match="Symbolic links"):
        prepare_workspace_permissions(workspace)
