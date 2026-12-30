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


@dataclass
class FunctionInfo:
    name: str
    qualified_name: str
    parameters: list[str]
    start_line: int
    end_line: int
    source_code: str
    docstring: str | None = None
    is_async: bool = False
    calls: list[str] = field(default_factory=list)


@dataclass
class ClassInfo:
    name: str
    qualified_name: str
    start_line: int
    end_line: int
    methods: list[str] = field(default_factory=list)
    docstring: str | None = None


@dataclass
class SourceAnalysis:
    file_path: str
    imports: list[str] = field(default_factory=list)
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)


@dataclass
class PatchFileChange:
    file_path: str
    added_lines: int
    deleted_lines: int

    @property
    def total_changed_lines(self) -> int:
        return self.added_lines + self.deleted_lines


@dataclass
class PatchValidationResult:
    is_valid: bool
    changed_files: list[PatchFileChange] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)

    @property
    def total_files(self) -> int:
        return len(self.changed_files)

    @property
    def total_changed_lines(self) -> int:
        return sum(change.total_changed_lines for change in self.changed_files)


@dataclass
class SandboxTestResult:
    exit_code: int | None
    duration_seconds: float
    output: str = field(repr=False)
    summary: TestSummary = field(default_factory=TestSummary)
    timed_out: bool = False
    execution_error: str | None = None

    @property
    def success(self) -> bool:
        return (
            self.exit_code == 0 and not self.timed_out and self.execution_error is None
        )


@dataclass
class RepairResult:
    commit_sha: str
    baseline: SandboxTestResult | None = None
    validation: PatchValidationResult | None = None
    post_patch: SandboxTestResult | None = None
    patch_applied: bool = False
    error: str | None = None

    @property
    def success(self) -> bool:
        return (
            self.error is None
            and self.baseline is not None
            and self.baseline.exit_code == 1
            and self.baseline.execution_error is None
            and not self.baseline.timed_out
            and self.validation is not None
            and self.validation.is_valid
            and self.patch_applied
            and self.post_patch is not None
            and self.post_patch.success
            and self.baseline.summary.total is not None
            and self.post_patch.summary.total == self.baseline.summary.total
            and self.post_patch.summary.passed == self.baseline.summary.total
        )
