from pathlib import Path

import pytest

from core.classifier import classify_failure
from core.log_parser import parse_log_file
from core.models import (
    ClassificationContext,
    FailedTest,
    FailureType,
    ParsedFailure,
)
from core.models import TestExecution as ExecutionRecord

FIXTURE_PATH = (
    Path(__file__).resolve().parents[2]
    / "eval/fixtures/failures/discount-calculation/failure.txt"
)


def create_failure(
    exception_type: str,
    message: str,
) -> ParsedFailure:
    return ParsedFailure(
        raw_log=f"{exception_type}: {message}",
        failed_tests=[
            FailedTest(
                test_name="test_invoice",
                file_path="tests/test_pricing.py",
                exception_type=exception_type,
                error_message=message,
            )
        ],
        exception_types=[exception_type],
        error_messages=[message],
    )


def test_classify_actual_ci_failure():
    failure = parse_log_file(FIXTURE_PATH)
    result = classify_failure(failure)

    assert result.failure_type == FailureType.CODE_BUG
    assert result.confidence == 0.65
    assert result.needs_human is True
    assert "AssertionError" in result.evidence


@pytest.mark.parametrize(
    ("exception", "message", "expected"),
    [
        (
            "ModuleNotFoundError",
            "No module named 'requests'",
            FailureType.MISSING_PACKAGE,
        ),
        (
            "KeyError",
            "Missing environment variable DATABASE_URL",
            FailureType.SETTINGS_PROBLEM,
        ),
        (
            "ZeroDivisionError",
            "division by zero",
            FailureType.CODE_BUG,
        ),
        (
            "AttributeError",
            "Object has no attribute",
            FailureType.CODE_BUG,
        ),
        (
            "RuntimeError",
            "Unexpected execution failure",
            FailureType.UNKNOWN,
        ),
        (
            "TimeoutError",
            "Request timed out",
            FailureType.UNKNOWN,
        ),
    ],
)
def test_classification_rules(exception, message, expected):
    failure = create_failure(exception, message)
    result = classify_failure(failure)

    assert result.failure_type == expected
    assert result.needs_human is True
    assert 0 <= result.confidence <= 1


def test_classify_flaky_test():
    failure = create_failure("TimeoutError", "Request timed out")

    context = ClassificationContext(
        execution_history=[
            ExecutionRecord(
                "test_invoice",
                "tests/test_pricing.py",
                "abc123",
                "python-3.12",
                True,
            ),
            ExecutionRecord(
                "test_invoice",
                "tests/test_pricing.py",
                "abc123",
                "python-3.12",
                False,
            ),
        ]
    )

    result = classify_failure(failure, context)

    assert result.failure_type == FailureType.FLAKY_TEST
    assert result.needs_human is True


@pytest.mark.parametrize(
    ("commit", "environment", "test_name"),
    [
        ("different-commit", "python-3.12", "test_invoice"),
        ("abc123", "python-3.11", "test_invoice"),
        ("abc123", "python-3.12", "test_another_invoice"),
    ],
)
def test_reject_unrelated_flaky_evidence(commit, environment, test_name):
    failure = create_failure("TimeoutError", "Request timed out")

    context = ClassificationContext(
        execution_history=[
            ExecutionRecord(
                "test_invoice",
                "tests/test_pricing.py",
                "abc123",
                "python-3.12",
                False,
            ),
            ExecutionRecord(
                test_name,
                "tests/test_pricing.py",
                commit,
                environment,
                True,
            ),
        ]
    )

    result = classify_failure(failure, context)

    assert result.failure_type == FailureType.UNKNOWN


def test_classify_wrong_test():
    failure = create_failure("AssertionError", "Unexpected discount")

    context = ClassificationContext(
        verified_test_mismatch=(
            "Requirement specifies 10% discount, but the test expects 20%."
        )
    )

    result = classify_failure(failure, context)

    assert result.failure_type == FailureType.WRONG_TEST
    assert result.needs_human is True
    assert context.verified_test_mismatch in result.evidence


def test_assertion_without_verified_context():
    failure = create_failure("AssertionError", "Unexpected discount")

    result = classify_failure(failure)

    assert result.failure_type == FailureType.CODE_BUG
    assert result.needs_human is True


def test_classify_empty_failure():
    failure = ParsedFailure(raw_log="")

    result = classify_failure(failure)

    assert result.failure_type == FailureType.UNKNOWN
    assert result.confidence == 0.0


def test_classify_missing_package_without_failed_tests():
    failure = ParsedFailure(
        raw_log="ModuleNotFoundError",
        exception_types=["ModuleNotFoundError"],
        error_messages=["No module named 'requests'"],
    )

    result = classify_failure(failure)

    assert result.failure_type == FailureType.MISSING_PACKAGE
