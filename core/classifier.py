import re

from core.models import (
    ClassificationContext,
    ClassificationResult,
    FailureType,
    ParsedFailure,
)

SETTINGS_PATTERN = re.compile(
    r"missing environment variable"
    r"|environment variable .+ not set"
    r"|required environment variable"
    r"|missing required configuration"
    r"|invalid configuration"
    r"|settings validation error",
    re.IGNORECASE,
)

CODE_BUG_EXCEPTIONS = {
    "AssertionError",
    "AttributeError",
    "IndexError",
    "KeyError",
    "NameError",
    "TypeError",
    "ZeroDivisionError",
}


def collect_evidence(failure: ParsedFailure) -> list[str]:
    evidence = set(failure.exception_types)
    evidence.update(failure.error_messages)

    for test in failure.failed_tests:
        if test.exception_type:
            evidence.add(test.exception_type)

        if test.error_message:
            evidence.add(test.error_message)

    return sorted(evidence)


def detect_flaky_tests(
    failure: ParsedFailure,
    context: ClassificationContext,
) -> list[str]:
    failed_tests = {(test.file_path, test.test_name) for test in failure.failed_tests}

    execution_groups = {}

    for execution in context.execution_history:
        test_identity = (
            execution.file_path,
            execution.test_name,
        )

        if test_identity not in failed_tests:
            continue

        key = (
            execution.file_path,
            execution.test_name,
            execution.commit_sha,
            execution.environment,
        )

        execution_groups.setdefault(key, set()).add(execution.passed)

    evidence = []

    for key, outcomes in execution_groups.items():
        if outcomes == {True, False}:
            file_path, test_name, commit, environment = key

            evidence.append(
                f"{file_path}::{test_name} has passed and failed "
                f"on commit {commit} in environment {environment}."
            )

    return sorted(evidence)


def classify_failure(
    failure: ParsedFailure,
    context: ClassificationContext | None = None,
) -> ClassificationResult:
    evidence = collect_evidence(failure)

    exception_types = set(failure.exception_types)

    for test in failure.failed_tests:
        if test.exception_type:
            exception_types.add(test.exception_type)

    # Rule 1: Missing dependency.
    if "ModuleNotFoundError" in exception_types:
        return ClassificationResult(
            failure_type=FailureType.MISSING_PACKAGE,
            confidence=0.85,
            reason="A required Python module could not be imported.",
            evidence=evidence,
            needs_human=True,
        )

    # Rule 2: Configuration problem.
    settings_matches = [item for item in evidence if SETTINGS_PATTERN.search(item)]

    if settings_matches:
        return ClassificationResult(
            failure_type=FailureType.SETTINGS_PROBLEM,
            confidence=0.85,
            reason="Evidence indicates a configuration problem.",
            evidence=settings_matches,
            needs_human=True,
        )

    if context is not None:
        # Rule 3: Verified test expectation mismatch.
        if (
            failure.failed_tests
            and context.verified_test_mismatch
            and context.verified_test_mismatch.strip()
        ):
            return ClassificationResult(
                failure_type=FailureType.WRONG_TEST,
                confidence=0.85,
                reason=("Verified evidence indicates an incorrect test expectation."),
                evidence=[
                    *evidence,
                    context.verified_test_mismatch,
                ],
                needs_human=True,
            )

        # Rule 4: Inconsistent historical test results.
        flaky_evidence = detect_flaky_tests(failure, context)

        if flaky_evidence:
            return ClassificationResult(
                failure_type=FailureType.FLAKY_TEST,
                confidence=0.85,
                reason=(
                    "Historical executions show inconsistent "
                    "test outcomes under matching conditions."
                ),
                evidence=[*evidence, *flaky_evidence],
                needs_human=True,
            )

    # Rule 5: Potential application code bug.
    matched_exceptions = exception_types & CODE_BUG_EXCEPTIONS

    if matched_exceptions:
        return ClassificationResult(
            failure_type=FailureType.CODE_BUG,
            confidence=0.65,
            reason=(
                "An exception suggests a potential code defect. "
                "Source code investigation is required."
            ),
            evidence=evidence,
            needs_human=True,
        )

    # Rule 6: Insufficient evidence.
    return ClassificationResult(
        failure_type=FailureType.UNKNOWN,
        confidence=0.0,
        reason="Insufficient evidence for reliable classification.",
        evidence=evidence,
        needs_human=True,
    )
