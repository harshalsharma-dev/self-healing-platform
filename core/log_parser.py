import re
from pathlib import Path

from core.models import FailedTest, ParsedFailure, TestSummary

FAILED_TEST_PATTERN = re.compile(
    r"^FAILED\s+(?P<file>\S+?\.py)::" r"(?P<test>.+?)(?:\s+-\s+(?P<error>.*))?$",
    re.MULTILINE,
)

EXCEPTION_PATTERN = re.compile(
    r"^(?P<type>(?:\w+\.)*\w*(?:Error|Exception|Warning))" r"(?::\s*(?P<message>.*))?$"
)

ERROR_LINE_PATTERN = re.compile(
    r"^E\s+(?P<error>.+)$",
    re.MULTILINE,
)

LOCATION_PATTERN = re.compile(
    r"^(?P<file>.+?\.py):(?P<line>\d+):\s*"
    r"(?P<exception>\w+(?:Error|Exception))\s*$",
    re.MULTILINE,
)

SUMMARY_PATTERN = re.compile(
    r"^=*\s*(?P<summary>.*?)\s+in\s+" r"(?P<duration>\d+(?:\.\d+)?)s\s*=*$",
    re.MULTILINE,
)

ANSI_ESCAPE_PATTERN = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def parse_exception(
    error: str,
) -> tuple[str | None, str | None]:
    match = EXCEPTION_PATTERN.match(error.strip())

    if not match:
        return None, error.strip() or None

    return match.group("type"), match.group("message")


def parse_failed_tests(raw_log: str) -> list[FailedTest]:
    failed_tests = []

    for match in FAILED_TEST_PATTERN.finditer(raw_log):
        error = match.group("error") or ""
        exception_type, error_message = parse_exception(error)

        failed_test = FailedTest(
            test_name=match.group("test"),
            file_path=match.group("file"),
            exception_type=exception_type,
            error_message=error_message,
        )

        failed_tests.append(failed_test)

    return failed_tests


def extract_error_details(
    raw_log: str,
) -> list[tuple[str, str | None, str | None, int]]:
    details = []

    for match in ERROR_LINE_PATTERN.finditer(raw_log):
        exception_type, message = parse_exception(match.group("error"))

        if exception_type is None:
            continue

        remaining_lines = raw_log[match.end() :].splitlines()

        for line in remaining_lines:
            stripped_line = line.strip()

            # Skip empty lines.
            if not stripped_line:
                continue

            # Skip additional pytest assertion explanations.
            if re.match(r"^E\s+\+", stripped_line):
                continue

            location = LOCATION_PATTERN.fullmatch(stripped_line)

            if location and location.group("exception") == exception_type:
                details.append(
                    (
                        location.group("file"),
                        exception_type,
                        message,
                        int(location.group("line")),
                    )
                )

            # Do not search beyond the current traceback.
            break

    return details


def attach_line_numbers(
    failed_tests: list[FailedTest],
    raw_log: str,
) -> None:
    details = extract_error_details(raw_log)

    for test in failed_tests:
        matching_lines = {
            line
            for file_path, exception, message, line in details
            if file_path == test.file_path
            and exception == test.exception_type
            and message == test.error_message
        }

        # Avoid assigning an incorrect location when ambiguous.
        if len(matching_lines) == 1:
            test.line_number = matching_lines.pop()


def parse_test_summary(raw_log: str) -> TestSummary:
    summary = TestSummary()

    matches = list(SUMMARY_PATTERN.finditer(raw_log))

    if not matches:
        return summary

    match = matches[-1]
    summary_text = match.group("summary")

    fields = {
        "passed": "passed",
        "failed": "failed",
        "errors?": "errors",
        "skipped": "skipped",
        "warnings?": "warnings",
    }

    found_counts = False

    for pattern, field_name in fields.items():
        count = re.search(
            rf"\b(\d+)\s+{pattern}\b",
            summary_text,
        )

        if count:
            setattr(summary, field_name, int(count.group(1)))
            found_counts = True

    if found_counts:
        summary.duration_seconds = float(match.group("duration"))

    collected = re.search(
        r"\bcollected\s+(\d+)\s+items?\b",
        raw_log,
    )

    if collected:
        summary.total = int(collected.group(1))

    return summary


def parse_log(raw_log: str) -> ParsedFailure:
    original_log = raw_log

    raw_log = ANSI_ESCAPE_PATTERN.sub("", raw_log)
    raw_log = raw_log.replace("\r\n", "\n")

    failed_tests = parse_failed_tests(raw_log)

    attach_line_numbers(failed_tests, raw_log)

    exception_types = set()
    error_messages = set()

    for test in failed_tests:
        if test.exception_type:
            exception_types.add(test.exception_type)

        if test.error_message:
            error_messages.add(test.error_message)

    for match in ERROR_LINE_PATTERN.finditer(raw_log):
        exception_type, message = parse_exception(match.group("error"))

        if exception_type:
            exception_types.add(exception_type)

            if message:
                error_messages.add(message)

    return ParsedFailure(
        raw_log=original_log,
        failed_tests=failed_tests,
        summary=parse_test_summary(raw_log),
        exception_types=sorted(exception_types),
        error_messages=sorted(error_messages),
    )


def parse_log_file(file_path: str | Path) -> ParsedFailure:
    path = Path(file_path)

    raw_log = path.read_text(encoding="utf-8")

    return parse_log(raw_log)
