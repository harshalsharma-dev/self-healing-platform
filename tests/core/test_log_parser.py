from pathlib import Path

from core.log_parser import parse_exception, parse_log, parse_log_file

FIXTURE_PATH = (
    Path(__file__).resolve().parents[2]
    / "eval/fixtures/failures/discount-calculation/failure.txt"
)


def test_parse_exception():
    exception, message = parse_exception(
        "ModuleNotFoundError: No module named 'requests'"
    )

    assert exception == "ModuleNotFoundError"
    assert message == "No module named 'requests'"


def test_parse_unknown_exception():
    exception, message = parse_exception("Unexpected failure")

    assert exception is None
    assert message == "Unexpected failure"


def test_parse_actual_failure_summary():
    result = parse_log_file(FIXTURE_PATH)

    assert result.summary.total == 10
    assert result.summary.passed == 8
    assert result.summary.failed == 2
    assert result.summary.warnings == 1
    assert result.summary.duration_seconds == 0.13


def test_parse_actual_failed_tests():
    result = parse_log_file(FIXTURE_PATH)

    assert len(result.failed_tests) == 2

    first, second = result.failed_tests

    assert first.test_name == "test_invoice_with_discount"
    assert first.file_path == "demo_app/tests/test_pricing.py"
    assert first.exception_type == "AssertionError"
    assert first.line_number == 32

    assert second.test_name == "test_invoice_with_full_discount"
    assert second.line_number == 47


def test_parse_unique_exceptions_and_messages():
    result = parse_log_file(FIXTURE_PATH)

    assert result.exception_types == ["AssertionError"]
    assert len(result.error_messages) == 2


def test_parse_successful_log():
    raw_log = """
collected 10 items
==================== 10 passed in 0.05s ====================
"""

    result = parse_log(raw_log)

    assert result.summary.total == 10
    assert result.summary.passed == 10
    assert result.failed_tests == []
    assert result.exception_types == []


def test_parse_empty_log():
    result = parse_log("")

    assert result.failed_tests == []
    assert result.exception_types == []
    assert result.error_messages == []
    assert result.summary.total is None


def test_parse_missing_line_number():
    raw_log = (
        "FAILED tests/test_sample.py::test_example - AssertionError: Invalid result"
    )

    result = parse_log(raw_log)

    assert len(result.failed_tests) == 1
    assert result.failed_tests[0].line_number is None


def test_parser_does_not_cross_traceback_boundary():
    raw_log = """
E       AssertionError: Invalid result
_____________________ another_test _____________________
tests/test_sample.py:50: AssertionError
FAILED tests/test_sample.py::test_example - AssertionError: Invalid result
"""

    result = parse_log(raw_log)

    assert len(result.failed_tests) == 1
    assert result.failed_tests[0].line_number is None


def test_parse_incomplete_log():
    result = parse_log("CI execution interrupted unexpectedly")

    assert result.summary.total is None
    assert result.summary.failed is None
    assert result.failed_tests == []


def test_parse_ansi_colored_log():
    raw_log = (
        "collected 1 item\n"
        "\x1b[31mFAILED demo_app/tests/test_pricing.py"
        "::test_invoice - AssertionError: Incorrect total"
        "\x1b[0m\n"
        "===== 1 failed in 0.10s =====\n"
    )

    parsed = parse_log(raw_log)

    assert len(parsed.failed_tests) == 1
    assert parsed.summary.failed == 1
    assert "AssertionError" in parsed.exception_types
    assert parsed.raw_log == raw_log


def test_parse_windows_line_endings():
    raw_log = (
        "collected 1 item\r\n"
        "FAILED demo_app/tests/test_pricing.py"
        "::test_invoice - KeyError: customer_id\r\n"
        "===== 1 failed in 0.10s =====\r\n"
    )

    parsed = parse_log(raw_log)

    assert len(parsed.failed_tests) == 1
    assert parsed.summary.failed == 1
    assert "KeyError" in parsed.exception_types
    assert parsed.raw_log == raw_log


def test_parse_collection_error():
    raw_log = (
        "collected 0 items / 1 error\n"
        "E   ModuleNotFoundError: No module named 'requests'\n"
        "ERROR demo_app/tests/test_export.py\n"
        "===== 1 error in 0.10s =====\n"
    )

    parsed = parse_log(raw_log)

    assert parsed.summary.total == 0
    assert parsed.summary.errors == 1
    assert "ModuleNotFoundError" in parsed.exception_types
    assert "No module named 'requests'" in parsed.error_messages
    assert parsed.failed_tests == []


def test_parse_multiple_exception_types():
    raw_log = (
        "collected 2 items\n"
        "FAILED demo_app/tests/test_orders.py"
        "::test_order - KeyError: customer_id\n"
        "FAILED demo_app/tests/test_pricing.py"
        "::test_price - TypeError: Invalid amount\n"
        "===== 2 failed in 0.10s =====\n"
    )

    parsed = parse_log(raw_log)

    assert len(parsed.failed_tests) == 2
    assert parsed.summary.failed == 2
    assert set(parsed.exception_types) == {
        "KeyError",
        "TypeError",
    }
