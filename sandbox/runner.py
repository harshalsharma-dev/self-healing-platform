import subprocess
import time
from pathlib import Path
from uuid import uuid4

from core.log_parser import parse_log
from core.models import SandboxTestResult

SANDBOX_IMAGE = "self-healing-sandbox:0.1"
DEFAULT_TIMEOUT = 60


def build_docker_command(
    workspace: Path,
    container_name: str,
) -> list[str]:
    return [
        "docker",
        "run",
        "--rm",
        "--name",
        container_name,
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
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,nodev,size=64m",
        "--mount",
        f"type=bind,source={workspace},target=/workspace,readonly",
        "--workdir",
        "/workspace",
        "--env",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1",
        SANDBOX_IMAGE,
        "python",
        "-m",
        "pytest",
        "demo_app/tests",
        "-v",
        "-p",
        "no:cacheprovider",
        "--color=no",
    ]


def cleanup_container(container_name: str) -> None:
    subprocess.run(
        ["docker", "rm", "-f", container_name],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )


def prepare_workspace_permissions(
    workspace: Path,
) -> None:
    for path in workspace.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Symbolic links are not allowed: {path}")

        if path.is_dir():
            path.chmod(0o755)
        elif path.is_file():
            path.chmod(0o644)
        else:
            raise ValueError(f"Unsupported workspace entry: {path}")

    workspace.chmod(0o755)


def run_tests(
    workspace_path: str | Path,
    timeout_seconds: int = DEFAULT_TIMEOUT,
) -> SandboxTestResult:
    workspace = Path(workspace_path).resolve()

    if not workspace.is_dir():
        raise ValueError("Workspace does not exist.")

    if not (workspace / "demo_app/tests").is_dir():
        raise ValueError("ShopLite test directory is missing.")

    if timeout_seconds <= 0:
        raise ValueError("Timeout must be positive.")

    container_name = f"self-healing-{uuid4().hex}"
    command = build_docker_command(
        workspace,
        container_name,
    )

    start_time = time.monotonic()

    exit_code = None
    output = ""
    timed_out = False
    execution_error = None

    try:
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
        )

        exit_code = result.returncode
        output = result.stdout

        if exit_code in {125, 126, 127}:
            execution_error = f"Docker execution failed: {exit_code}"

    except subprocess.TimeoutExpired as exc:
        timed_out = True

        if isinstance(exc.stdout, bytes):
            output = exc.stdout.decode(
                "utf-8",
                errors="replace",
            )
        else:
            output = exc.stdout or ""

        execution_error = f"Sandbox exceeded {timeout_seconds} seconds."

    except OSError as exc:
        execution_error = str(exc)

    finally:
        try:
            cleanup_container(container_name)
        except (OSError, subprocess.SubprocessError) as exc:
            cleanup_error = f"Container cleanup failed: {exc}"
            execution_error = (
                f"{execution_error}; {cleanup_error}"
                if execution_error
                else cleanup_error
            )

    duration = time.monotonic() - start_time
    parsed = parse_log(output)

    return SandboxTestResult(
        exit_code=exit_code,
        duration_seconds=round(duration, 4),
        output=output,
        summary=parsed.summary,
        timed_out=timed_out,
        execution_error=execution_error,
    )
