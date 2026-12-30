import hashlib
import subprocess
from pathlib import Path

from core.models import RepairResult
from core.patch_validator import validate_patch
from sandbox.runner import prepare_workspace_permissions, run_tests
from sandbox.workspace import create_workspace, resolve_commit


def snapshot_files(workspace: Path) -> dict[str, str]:
    snapshot = {}

    for path in workspace.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link: {path}")

        if path.is_file():
            relative_path = path.relative_to(workspace).as_posix()
            snapshot[relative_path] = hashlib.sha256(path.read_bytes()).hexdigest()

    return snapshot


def execute_repair(
    repository_path: str | Path,
    commit_sha: str,
    patch: str,
    timeout_seconds: int = 60,
) -> RepairResult:
    result = RepairResult(commit_sha=commit_sha)

    try:
        repository = Path(repository_path).resolve()

        result.commit_sha = resolve_commit(
            repository,
            commit_sha,
        )

        with create_workspace(repository, result.commit_sha) as workspace:
            prepare_workspace_permissions(workspace)

            # Step 1: Reproduce original failure.
            result.baseline = run_tests(
                workspace,
                timeout_seconds=timeout_seconds,
            )

            if (
                result.baseline.exit_code != 1
                or result.baseline.execution_error is not None
                or result.baseline.timed_out
                or not result.baseline.summary.failed
                or not result.baseline.summary.total
            ):
                result.error = "Baseline test failure could not be reproduced."
                return result

            # Step 2: Validate proposed patch.
            result.validation = validate_patch(
                patch,
                workspace,
            )

            if not result.validation.is_valid:
                result.error = "Patch safety validation failed."
                return result

            # Step 3: Capture original file hashes.
            original_files = snapshot_files(workspace)

            # Step 4: Check patch applicability.
            subprocess.run(
                ["git", "apply", "--check", "-"],
                input=patch,
                text=True,
                capture_output=True,
                cwd=workspace,
                timeout=10,
                check=True,
            )

            # Step 5: Apply patch.
            subprocess.run(
                ["git", "apply", "-"],
                input=patch,
                text=True,
                capture_output=True,
                cwd=workspace,
                timeout=10,
                check=True,
            )

            result.patch_applied = True

            # Step 6: Verify actual modified files.
            modified_files = snapshot_files(workspace)

            if original_files.keys() != modified_files.keys():
                result.error = "Unexpected file creation or deletion."
                return result

            actual_changes = {
                path
                for path in original_files
                if original_files[path] != modified_files[path]
            }

            expected_changes = {
                change.file_path for change in result.validation.changed_files
            }

            if actual_changes != expected_changes:
                result.error = "Actual file changes do not match validated patch."
                return result

            # Step 7: Run complete test suite again.
            result.post_patch = run_tests(
                workspace,
                timeout_seconds=timeout_seconds,
            )

            if not result.success:
                result.error = "Post-patch test verification failed."

    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        result.error = f"Repair execution failed: {exc}"

    return result
