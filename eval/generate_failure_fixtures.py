import json
from pathlib import Path

FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "failures"

SCENARIOS = [
    (
        "FAIL-002",
        "missing-dictionary-key",
        "test_invoice_metadata",
        "KeyError",
        "'customer_id'",
        "code_bug",
    ),
    (
        "FAIL-003",
        "incorrect-data-type",
        "test_calculate_price",
        "TypeError",
        "unsupported operand type(s) for +: 'int' and 'str'",
        "code_bug",
    ),
    (
        "FAIL-004",
        "division-by-zero",
        "test_average_order_amount",
        "ZeroDivisionError",
        "division by zero",
        "code_bug",
    ),
    (
        "FAIL-005",
        "missing-package",
        "test_export_invoice",
        "ModuleNotFoundError",
        "No module named 'invoice_exporter'",
        "missing_package",
    ),
    (
        "FAIL-006",
        "missing-environment-variable",
        "test_application_settings",
        "RuntimeError",
        "Missing environment variable: APP_SECRET",
        "settings_problem",
    ),
    (
        "FAIL-007",
        "invalid-configuration",
        "test_configuration",
        "ValueError",
        "Invalid configuration: unsupported application mode",
        "settings_problem",
    ),
    (
        "FAIL-008",
        "flaky-test",
        "test_order_processing_time",
        "AssertionError",
        "Order processing exceeded expected duration",
        "flaky_test",
    ),
    (
        "FAIL-009",
        "wrong-test-expectation",
        "test_invoice_rounding",
        "AssertionError",
        "assert 100.01 == 100.00",
        "wrong_test",
    ),
    (
        "FAIL-010",
        "unknown-failure",
        "test_external_operation",
        "RuntimeError",
        "Unexpected operation failure",
        "unknown",
    ),
]


def write_json(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, indent=2) + "\n",
        encoding="utf-8",
    )


def generate_log(
    file_path: str,
    test_name: str,
    exception: str,
    message: str,
) -> str:
    return f"""==================== test session starts ====================
platform linux -- Python 3.12.3
collected 10 items

{file_path}::{test_name} FAILED

=================================== FAILURES ===================================
________________________ {test_name} ________________________

E       {exception}: {message}

{file_path}:25: {exception}

=========================== short test summary info ============================
FAILED {file_path}::{test_name} - {exception}: {message}
======================== 1 failed, 9 passed in 0.15s =========================
"""


def build_context(
    case_id: str,
    file_path: str,
    test_name: str,
) -> dict:
    context = {}

    if case_id == "FAIL-008":
        context["execution_history"] = [
            {
                "file_path": file_path,
                "test_name": test_name,
                "commit_sha": "abc1234",
                "environment": "python-3.12-linux",
                "passed": passed,
            }
            for passed in [True, False, True, False]
        ]

    if case_id == "FAIL-009":
        context["verified_test_mismatch"] = (
            "The approved pricing specification requires "
            "ROUND_HALF_UP rounding. The expected test value "
            "does not match that specification."
        )

    return context


def generate_fixtures() -> None:
    for scenario in SCENARIOS:
        (
            case_id,
            name,
            test_name,
            exception,
            message,
            failure_type,
        ) = scenario

        directory = FIXTURE_ROOT / name
        directory.mkdir(parents=True, exist_ok=True)

        file_path = f"demo_app/tests/{test_name}.py"

        raw_log = generate_log(
            file_path,
            test_name,
            exception,
            message,
        )

        (directory / "failure.txt").write_text(
            raw_log,
            encoding="utf-8",
        )

        metadata = {
            "case_id": case_id,
            "title": name.replace("-", " ").title(),
            "application": "ShopLite",
            "source": "synthetic",
            "total_tests": 10,
            "passed_tests": 9,
            "failed_tests": 1,
            "context": build_context(
                case_id,
                file_path,
                test_name,
            ),
        }

        ground_truth = {
            "case_id": case_id,
            "failure_type": failure_type,
            "exception_type": exception,
        }

        write_json(directory / "metadata.json", metadata)
        write_json(directory / "ground_truth.json", ground_truth)

        print(f"Generated: {case_id} - {name}")

    print(f"\nSynthetic fixtures generated: {len(SCENARIOS)}")


if __name__ == "__main__":
    generate_fixtures()
