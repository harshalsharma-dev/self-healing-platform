
# Self-Healing Software Engineering Platform

## Overview

An AI-powered software engineering platform designed to investigate
CI failures, identify root causes, propose safe code patches, and
validate fixes through automated testing and human approval.

The project follows a stage-wise implementation approach, starting
with a simple demo application and gradually integrating Python,
FastAPI, PySpark, Generative AI, RAG, AI agents, and MCP.

## Demo Application - ShopLite

ShopLite is a lightweight e-commerce backend used to generate,
reproduce, and investigate software failures.

### Features

- Order creation and retrieval
- Invoice generation
- Discount and pricing calculations
- Request validation and error handling
- Automated testing
- GitHub Actions CI pipeline

## Technology Stack

### Currently Implemented

- Python 3.12
- FastAPI
- Pydantic
- Pytest
- Ruff
- GitHub Actions

### Planned Integrations

- PostgreSQL
- PySpark
- Ollama and local LLMs
- RAG and vector search
- LangGraph
- MCP
- Docker-based sandbox

## Project Structure

```text
self-healing-platform/
├── app/                # Main platform API
├── core/               # Failure investigation logic
├── index/              # Code indexing and retrieval
├── agents/             # AI agent workflows
├── mcp_server/         # MCP tools and server
├── sandbox/            # Isolated code execution
├── spark_jobs/         # Data processing and analytics
├── eval/               # Evaluation datasets and metrics
├── demo_app/           # ShopLite application
│   ├── main.py
│   ├── models.py
│   ├── orders.py
│   ├── pricing.py
│   └── tests/
├── docs/               # Project documentation
├── .github/workflows/  # CI pipeline
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Local Setup

```bash
git clone https://github.com/harshalsharma-dev/self-healing-platform.git
cd self-healing-platform

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

## Run ShopLite

```bash
uvicorn demo_app.main:app --reload --port 8001
```

Swagger UI: http://localhost:8001/docs

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /orders | Create an order |
| GET | /orders/{order_id} | Retrieve an order |
| GET | /orders/{order_id}/invoice | Generate an invoice |

## Testing and Code Quality

```bash
python -m pytest
ruff check .
ruff format --check .
```

The initial baseline contains 10 automated tests covering order
management, validation, invoice generation, and discount calculations.

## Continuous Integration

GitHub Actions automatically runs linting, formatting checks,
and automated tests on pushes and pull requests.

Test logs and JUnit XML reports are uploaded as workflow artifacts.

## Failure Dataset

The first intentional failure scenario demonstrates an incorrect
discount calculation.

- Case ID: FAIL-001
- Failure type: Business logic bug
- Baseline: 10 passed tests
- Buggy execution: 8 passed and 2 failed tests
- Bug branch: bug/incorrect-discount-calculation

Failure artifacts are maintained under:

`eval/fixtures/failures/discount-calculation/`

Ground truth is reserved for evaluation and must not be exposed
to investigation agents or retrieval pipelines.

## Implementation Roadmap

| Stage | Description |
|-------|-------------|
| 0 | Project setup, ShopLite and CI |
| 1 | Python failure investigation |
| 2 | FastAPI platform backend |
| 3 | PySpark analytics |
| 4 | Generative AI fundamentals |
| 5 | Retrieval-Augmented Generation |
| 6 | AI agents and MCP integration |
| 7 | Fine-tuning, optimization and final deployment |

## Current Limitations

- ShopLite uses in-memory storage.
- Orders are reset when the application restarts.
- AI-based investigation and repair are not implemented yet.
- A non-blocking Starlette TestClient deprecation warning is known.

## Safety Principles

- Use synthetic data only.
- Validate proposed patches before execution.
- Protect sensitive files and configurations.
- Execute future repair tests in an isolated sandbox.
- Require human approval before creating repair pull requests.
- Never allow autonomous merging of AI-generated patches.
