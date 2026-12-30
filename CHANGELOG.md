
# Changelog

## Unreleased - Stage 0

### Added

- Initial project repository and modular directory structure.
- Python virtual environment and dependency configuration.
- Ruff and Pytest configuration.
- ShopLite FastAPI demo application.
- Order creation and retrieval functionality.
- Invoice generation and discount calculations.
- Request validation and error handling.
- Ten automated test cases.
- GitHub Actions CI pipeline.
- Automated test log and JUnit XML artifact generation.
- Intentional discount calculation failure scenario.
- Initial failure dataset and evaluation metadata.
- Project documentation and first architecture decision record.

### Verified

- All three ShopLite API endpoints.
- All ten baseline automated tests.
- Ruff linting and formatting.
- Successful baseline CI execution.
- Expected CI failure with two failed tests.

### Known Issues

- Non-blocking Starlette TestClient deprecation warning.
- In-memory storage does not persist across application restarts.


### Stage 1 - Python Foundation

Completed: 2026-12-30

#### Added

- Structured failure and repair data models.
- CI failure log parser with ANSI and CRLF support.
- Normalized SHA-256 failure fingerprinting.
- Rule-based failure classification.
- AST-based Python source analysis.
- Patch safety validation.
- Temporary Git commit workspace management.
- Restricted Docker sandbox execution.
- Reusable repair verification workflow.
- Nine synthetic failure fixtures.
- Failure classification evaluation pipeline.
- Automated parser, security and workflow tests.
- Stage 1 documentation and architecture decision.

#### Verified

- 154 automated tests passed.
- All Ruff checks passed.
- All 10 development failure scenarios classified correctly.
- All 10 failure fingerprints generated and unique.
- Successful manual repair of the intentional discount bug.
- Original repository preserved during repair execution.
