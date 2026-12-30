from copy import deepcopy
from pathlib import Path

from core.fingerprinting import (
    generate_failure_fingerprint,
    generate_test_fingerprint,
    is_duplicate_failure,
    normalize_error_message,
    normalize_file_path,
)
from core.log_parser import parse_log_file
from core.models import FailedTest, ParsedFailure

FIXTURE_PATH = (
    Path(__file__).resolve().parents[2]
    / "eval/fixtures/failures/discount-calculation/failure.txt"
)


def test_normalize_memory_addresses():
    first = "TestClient object at 0x7fc74843e8a0"
    second = "TestClient object at 0x8ab123456789"

    assert normalize_error_message(first) == normalize_error_message(second)
    assert normalize_error_message(first) == ("TestClient object at <MEMORY_ADDRESS>")


def test_normalize_timestamps():
    first = "Failure occurred at 2026-12-29T10:30:00Z"
    second = "Failure occurred at 2026-12-30T12:45:00Z"

    assert normalize_error_message(first) == normalize_error_message(second)


def test_normalize_whitespace():
    first = "AssertionError:   Invalid    result"
    second = "AssertionError: Invalid result"

    assert normalize_error_message(first) == normalize_error_message(second)


def test_normalize_ansi_characters():
    message = "\x1b[31mAssertionError\x1b[0m"

    assert normalize_error_message(message) == "AssertionError"


def test_normalize_file_paths():
    first = "./demo_app/tests/test_pricing.py"
    second = r"demo_app\tests\test_pricing.py"

    assert normalize_file_path(first) == normalize_file_path(second)


def test_preserve_assertion_values():
    first = "assert 3850 == 3150"
    second = "assert 4000 == 3150"

    assert normalize_error_message(first) != normalize_error_message(second)


def test_generate_individual_test_fingerprint():
    failed_test = FailedTest(
        test_name="test_invoice",
        file_path="tests/test_pricing.py",
        exception_type="AssertionError",
        error_message="Invalid invoice total",
        line_number=32,
    )

    fingerprint = generate_test_fingerprint(failed_test)

    assert len(fingerprint) == 64
    assert fingerprint == generate_test_fingerprint(failed_test)


def test_generate_actual_failure_fingerprint():
    failure = parse_log_file(FIXTURE_PATH)

    fingerprint = generate_failure_fingerprint(failure)

    assert fingerprint is not None
    assert len(fingerprint) == 64


def test_ignore_variable_execution_details():
    original = parse_log_file(FIXTURE_PATH)
    duplicate = deepcopy(original)

    duplicate.summary.duration_seconds = 5.25
    duplicate.raw_log = "Different execution log"
    duplicate.failed_tests.reverse()

    for test in duplicate.failed_tests:
        if test.line_number is not None:
            test.line_number += 10

    assert is_duplicate_failure(original, duplicate)


def test_ignore_duplicate_test_entries():
    original = parse_log_file(FIXTURE_PATH)
    duplicate = deepcopy(original)

    duplicate.failed_tests.append(deepcopy(duplicate.failed_tests[0]))

    assert is_duplicate_failure(original, duplicate)


def test_detect_different_error_messages():
    original = parse_log_file(FIXTURE_PATH)
    different = deepcopy(original)

    different.failed_tests[0].error_message = "Different failure"

    assert not is_duplicate_failure(original, different)


def test_detect_different_test_names():
    original = parse_log_file(FIXTURE_PATH)
    different = deepcopy(original)

    different.failed_tests[0].test_name = "test_another_invoice"

    assert not is_duplicate_failure(original, different)


def test_empty_failure_has_no_fingerprint():
    failure = ParsedFailure(raw_log="")

    assert generate_failure_fingerprint(failure) is None


def test_empty_failures_are_not_duplicates():
    first = ParsedFailure(raw_log="")
    second = ParsedFailure(raw_log="")

    assert not is_duplicate_failure(first, second)


def test_fingerprint_without_failed_tests():
    failure = ParsedFailure(
        raw_log="ModuleNotFoundError: No module named 'requests'",
        exception_types=["ModuleNotFoundError"],
        error_messages=["No module named 'requests'"],
    )

    fingerprint = generate_failure_fingerprint(failure)

    assert fingerprint is not None
    assert len(fingerprint) == 64
