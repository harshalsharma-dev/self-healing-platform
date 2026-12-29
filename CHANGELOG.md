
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
