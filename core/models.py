from dataclasses import dataclass, field
from enum import StrEnum


class FailureType(StrEnum):
    CODE_BUG = "code_bug"
    FLAKY_TEST = "flaky_test"
    MISSING_PACKAGE = "missing_package"
    SETTINGS_PROBLEM = "settings_problem"
    WRONG_TEST = "wrong_test"
    UNKNOWN = "unknown"


@dataclass
class FailedTest:
    test_name: str
    file_path: str
    exception_type: str | None = None
    error_message: str | None = None
    line_number: int | None = None


@dataclass
class TestSummary:
    total: int | None = None
    passed: int | None = None
    failed: int | None = None
    errors: int | None = None
    skipped: int | None = None
    warnings: int | None = None
    duration_seconds: float | None = None


@dataclass
class ParsedFailure:
    raw_log: str = field(repr=False)
    failed_tests: list[FailedTest] = field(default_factory=list)
    summary: TestSummary = field(default_factory=TestSummary)
    exception_types: list[str] = field(default_factory=list)
    error_messages: list[str] = field(default_factory=list)


@dataclass
class ClassificationResult:
    failure_type: FailureType
    confidence: float
    reason: str
    evidence: list[str] = field(default_factory=list)
    needs_human: bool = True


@dataclass
class TestExecution:
    test_name: str
    file_path: str
    commit_sha: str
    environment: str
    passed: bool


@dataclass
class ClassificationContext:
    execution_history: list[TestExecution] = field(default_factory=list)
    verified_test_mismatch: str | None = None
