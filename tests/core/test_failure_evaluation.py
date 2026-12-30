from eval.evaluate_failures import evaluate_all


def test_all_failure_fixtures_available():
    results = evaluate_all()

    assert len(results) == 10
    assert len({result["case_id"] for result in results}) == 10


def test_all_failure_classifications():
    results = evaluate_all()

    assert all(result["correct"] for result in results)


def test_all_failure_summaries():
    results = evaluate_all()

    assert all(result["summary_matches"] for result in results)


def test_all_exceptions_detected():
    results = evaluate_all()

    assert all(result["exception_detected"] for result in results)


def test_unique_failure_fingerprints():
    results = evaluate_all()

    fingerprints = [result["fingerprint"] for result in results]

    assert all(fingerprints)
    assert len(set(fingerprints)) == len(results)


def test_unknown_failure_requires_human():
    results = evaluate_all()

    unknown = next(result for result in results if result["case_id"] == "FAIL-010")

    assert unknown["predicted"] == "unknown"
    assert unknown["confidence"] == 0.0
    assert unknown["needs_human"]


def test_all_failure_categories_covered():
    results = evaluate_all()

    categories = {result["predicted"] for result in results}

    assert categories == {
        "code_bug",
        "flaky_test",
        "missing_package",
        "settings_problem",
        "wrong_test",
        "unknown",
    }
