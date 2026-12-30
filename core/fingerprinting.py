import hashlib
import json
import re

from core.models import FailedTest, ParsedFailure

MEMORY_ADDRESS_PATTERN = re.compile(r"(?<= at )0x[0-9a-fA-F]+\b")

TIMESTAMP_PATTERN = re.compile(
    r"\b\d{4}-\d{2}-\d{2}[T ]"
    r"\d{2}:\d{2}:\d{2}"
    r"(?:\.\d+)?"
    r"(?:Z|[+-]\d{2}:\d{2})?\b"
)

ANSI_PATTERN = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")

WHITESPACE_PATTERN = re.compile(r"\s+")


def normalize_error_message(message: str | None) -> str:
    if not message:
        return ""

    normalized = ANSI_PATTERN.sub("", message)

    normalized = MEMORY_ADDRESS_PATTERN.sub("<MEMORY_ADDRESS>", normalized)

    normalized = TIMESTAMP_PATTERN.sub("<TIMESTAMP>", normalized)

    normalized = WHITESPACE_PATTERN.sub(" ", normalized)

    return normalized.strip()


def normalize_file_path(file_path: str) -> str:
    normalized = file_path.strip().replace("\\", "/")

    while normalized.startswith("./"):
        normalized = normalized[2:]

    return normalized


def generate_hash(data: dict) -> str:
    serialized = json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def generate_test_fingerprint(failed_test: FailedTest) -> str:
    fingerprint_data = {
        "file_path": normalize_file_path(failed_test.file_path),
        "test_name": failed_test.test_name.strip(),
        "exception_type": failed_test.exception_type or "",
        "error_message": normalize_error_message(failed_test.error_message),
    }

    return generate_hash(fingerprint_data)


def generate_failure_fingerprint(
    failure: ParsedFailure,
) -> str | None:
    test_fingerprints = sorted(
        {generate_test_fingerprint(test) for test in failure.failed_tests}
    )

    exception_types = sorted(set(failure.exception_types))

    error_messages = sorted(
        {
            normalize_error_message(message)
            for message in failure.error_messages
            if message.strip()
        }
    )

    # Avoid generating identical fingerprints for empty logs.
    if not test_fingerprints and not error_messages:
        return None

    fingerprint_data = {
        "version": 1,
        "failed_tests": test_fingerprints,
        "exception_types": exception_types,
        "error_messages": error_messages,
    }

    return generate_hash(fingerprint_data)


def is_duplicate_failure(
    first: ParsedFailure,
    second: ParsedFailure,
) -> bool:
    first_fingerprint = generate_failure_fingerprint(first)
    second_fingerprint = generate_failure_fingerprint(second)

    return first_fingerprint is not None and first_fingerprint == second_fingerprint
