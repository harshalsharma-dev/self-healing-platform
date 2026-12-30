
# Stage 1 - Python Foundation

## Objective

Build the core failure analysis and repair verification
functionality using Python without AI or LLM integration.

## Implemented Components

| Component | File |
|---|---|
| Failure data models | core/models.py |
| CI log parser | core/log_parser.py |
| Failure fingerprinting | core/fingerprinting.py |
| Rule-based classifier | core/classifier.py |
| AST source analyzer | core/code_analyzer.py |
| Patch safety validator | core/patch_validator.py |
| Workspace manager | sandbox/workspace.py |
| Docker test runner | sandbox/runner.py |
| Repair workflow | core/repair_workflow.py |
| Failure fixture generator | eval/generate_failure_fixtures.py |
| Evaluation pipeline | eval/evaluate_failures.py |

## Failure Processing Workflow

1. Read and parse CI failure logs.
2. Extract failed tests, exceptions and test summaries.
3. Generate normalized SHA-256 fingerprints.
4. Classify failures using deterministic rules.
5. Analyze Python source code using AST.
6. Validate a manually proposed patch.
7. Export the failing commit into a temporary workspace.
8. Reproduce the failure inside Docker.
9. Apply the validated patch.
10. Verify actual file changes.
11. Execute the complete ShopLite test suite.
12. Return repair results and clean up resources.

## Supported Failure Categories

- Code bug
- Flaky test
- Missing package
- Settings problem
- Wrong test
- Unknown failure

## Patch Safety Rules

- Maximum two changed files.
- Maximum 40 added and deleted lines combined.
- Only existing Python source files under demo_app.
- No modification of tests, authentication or configuration.
- No file creation, deletion or renaming.
- No path traversal or symbolic links.

## Sandbox Security

- Non-root container execution.
- Network access disabled.
- Read-only container filesystem.
- Read-only workspace mount during test execution.
- CPU, memory and process limits.
- Execution timeout.
- Linux capabilities removed.
- Automatic temporary workspace cleanup.

## Evaluation Results

| Metric | Result |
|---|---|
| Total failure scenarios | 10 |
| Actual CI failure scenarios | 1 |
| Synthetic scenarios | 9 |
| Correct classifications | 10/10 |
| Development dataset accuracy | 100% |
| Parser verification | 10/10 |
| Unique fingerprints | 10 |
| Automated tests | 154 passed |

## Manual Repair Verification

The intentional discount calculation bug was reproduced
using the original failing Git commit.

Before applying the patch:

- Passed tests: 8
- Failed tests: 2

After applying the validated patch:

- Passed tests: 10
- Failed tests: 0

The original repository remained unchanged.

## Running the Project Checks

Build the sandbox image:

    docker build -t self-healing-sandbox:0.1 -f sandbox/Dockerfile .

Run automated tests:

    python -m pytest -q

Run failure evaluation:

    python -m eval.evaluate_failures

Run code quality checks:

    ruff check .
    ruff format --check .

## Known Limitations

- Classification is rule-based.
- Confidence scores are heuristic values.
- Evaluation uses a small controlled development dataset.
- AST analysis does not resolve runtime behavior.
- Patches are manually provided.
- Patch validation does not guarantee semantic correctness.
- Test count verification does not guarantee test identity.
- Sandbox isolation requires further production hardening.
- Collection errors do not have dedicated failure records.
- No AI, database or platform API integration yet.
- One non-blocking Starlette deprecation warning remains.

## Next Stage

Stage 2 will expose the Python functionality through FastAPI
and introduce persistent storage, authentication, background
jobs and audit tracking.
