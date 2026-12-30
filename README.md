
# Self-Healing Software Engineering Platform

## Overview

A software engineering platform designed to investigate CI failures,
identify root causes, propose safe patches, and verify fixes through
automated testing and human approval.

The project follows a stage-wise approach using Python, FastAPI,
PySpark, Generative AI, RAG, AI agents, and MCP.

## Demo Application - ShopLite

A lightweight e-commerce backend used to reproduce and investigate
software failures.

- Order creation and retrieval
- Invoice generation and discount calculations
- Request validation and error handling
- Automated testing and GitHub Actions CI

## Technology Stack

**Implemented:** Python 3.12, FastAPI (ShopLite), Pydantic,
Pytest, Ruff, Docker, GitHub Actions.

**Planned:** PostgreSQL, PySpark, Ollama, RAG, LangGraph and MCP.

## Project Structure

```text
self-healing-platform/
├── app/           # Platform API
├── core/          # Failure analysis and repair logic
├── index/         # Code indexing and retrieval
├── agents/        # AI agent workflows
├── mcp_server/    # MCP integration
├── sandbox/       # Isolated test execution
├── spark_jobs/    # Data analytics
├── eval/          # Failure datasets and evaluation
├── demo_app/      # ShopLite application
├── tests/         # Automated tests
└── docs/          # Project documentation
```

## Local Setup

```bash
git clone https://github.com/harshalsharma-dev/self-healing-platform.git
cd self-healing-platform
git switch stage-1-python

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run ShopLite

```bash
uvicorn demo_app.main:app --reload --port 8001
```

Swagger UI: http://localhost:8001/docs

## Stage 1 - Python Foundation

- CI failure log parsing and fingerprinting.
- Rule-based failure classification.
- AST-based source code analysis.
- Patch safety validation.
- Temporary Git workspaces and Docker sandbox.
- Baseline and post-patch test verification.
- Failure dataset generation and evaluation.

## Testing and Evaluation

```bash
ruff check .
ruff format --check .
python -m pytest -q
python -m eval.evaluate_failures
```

Build the sandbox image:

```bash
docker build -t self-healing-sandbox:0.1 -f sandbox/Dockerfile .
```

### Results

| Metric | Result |
|--------|--------|
| Automated tests | 154 passed |
| Failure scenarios | 10 |
| Classification accuracy | 100% |
| Parser verification | 10/10 |
| Unique fingerprints | 10 |
| Manual repair | 8/10 to 10/10 passed |

Accuracy is measured on a controlled development dataset.

## Implementation Roadmap

| Stage | Description | Status |
|-------|-------------|--------|
| 0 | Project setup, ShopLite and CI | Completed |
| 1 | Python failure investigation | Completed |
| 2 | FastAPI platform backend | Pending |
| 3 | PySpark analytics | Pending |
| 4 | Generative AI | Pending |
| 5 | RAG | Pending |
| 6 | AI agents and MCP | Pending |
| 7 | Fine-tuning and deployment | Pending |

## Safety and Limitations

- Protect tests, sensitive files and configurations.
- Validate patches before execution.
- Execute tests in an isolated Docker sandbox.
- Preserve the original repository.
- Keep evaluation ground truth separate from investigation.
- Require human approval before creating repair PRs.
- Currently, classification is rule-based and patches are manual.
- AI integration and production security hardening are pending.

## Documentation

- [Stage 1 Documentation](docs/STAGE_1_PYTHON.md)
- [Architecture Decisions](docs/decisions/)
- [Changelog](CHANGELOG.md)
