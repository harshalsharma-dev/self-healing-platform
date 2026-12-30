import json
from collections import Counter
from pathlib import Path

from core.classifier import classify_failure
from core.fingerprinting import generate_failure_fingerprint
from core.log_parser import parse_log_file
from core.models import ClassificationContext, TestExecution

FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "failures"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_context(metadata: dict) -> ClassificationContext:
    context = metadata.get("context", {})

    history = [
        TestExecution(**execution) for execution in context.get("execution_history", [])
    ]

    return ClassificationContext(
        execution_history=history,
        verified_test_mismatch=context.get("verified_test_mismatch"),
    )


def evaluate_case(directory: Path) -> dict:
    metadata = load_json(directory / "metadata.json")

    # Parse raw failure log.
    parsed = parse_log_file(directory / "failure.txt")

    # Generate failure fingerprint.
    fingerprint = generate_failure_fingerprint(parsed)

    # Load supporting evidence.
    context = load_context(metadata)

    # Predict failure category.
    classification = classify_failure(parsed, context)

    # Ground truth is loaded only after prediction.
    ground_truth = load_json(directory / "ground_truth.json")

    expected = ground_truth["failure_type"]
    predicted = classification.failure_type.value

    summary_matches = (
        parsed.summary.total == metadata["total_tests"]
        and parsed.summary.passed == metadata["passed_tests"]
        and parsed.summary.failed == metadata["failed_tests"]
    )

    exception_detected = ground_truth["exception_type"] in parsed.exception_types

    return {
        "case_id": metadata["case_id"],
        "title": metadata["title"],
        "source": metadata["source"],
        "expected": expected,
        "predicted": predicted,
        "confidence": classification.confidence,
        "reason": classification.reason,
        "correct": expected == predicted,
        "fingerprint": fingerprint,
        "summary_matches": summary_matches,
        "exception_detected": exception_detected,
        "needs_human": classification.needs_human,
    }


def evaluate_all() -> list[dict]:
    results = [
        evaluate_case(directory)
        for directory in FIXTURE_ROOT.iterdir()
        if directory.is_dir()
    ]

    return sorted(results, key=lambda result: result["case_id"])


def print_report(results: list[dict]) -> None:
    total = len(results)

    correct = sum(result["correct"] for result in results)

    parsed_correctly = sum(
        result["summary_matches"] and result["exception_detected"] for result in results
    )

    fingerprints = [
        result["fingerprint"] for result in results if result["fingerprint"] is not None
    ]

    unique_fingerprints = len(set(fingerprints))

    accuracy = correct / total * 100 if total else 0

    print("=" * 75)
    print("FAILURE CLASSIFICATION EVALUATION")
    print("=" * 75)

    for result in results:
        status = "PASS" if result["correct"] else "FAIL"

        print(f"\n{result['case_id']} - {result['title']}")
        print(f"Expected:   {result['expected']}")
        print(f"Predicted:  {result['predicted']}")
        print(f"Confidence: {result['confidence']:.2f}")
        print(f"Status:     {status}")

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total scenarios:       {total}")
    print(f"Correct predictions:   {correct}")
    print(f"Incorrect predictions: {total - correct}")
    print(f"Classification accuracy: {accuracy:.2f}%")
    print(f"Parser verification:   {parsed_correctly}/{total}")
    print(f"Generated fingerprints: {len(fingerprints)}")
    print(f"Unique fingerprints:   {unique_fingerprints}")

    print("\n========== CATEGORY DISTRIBUTION ==========")

    distribution = Counter(result["predicted"] for result in results)

    for category, count in sorted(distribution.items()):
        print(f"{category}: {count}")

    print("\n========== INCORRECT PREDICTIONS ==========")

    incorrect = [result for result in results if not result["correct"]]

    if not incorrect:
        print("None")
    else:
        for result in incorrect:
            print(
                f"{result['case_id']}: "
                f"expected={result['expected']}, "
                f"predicted={result['predicted']}"
            )


if __name__ == "__main__":
    evaluation_results = evaluate_all()
    print_report(evaluation_results)
