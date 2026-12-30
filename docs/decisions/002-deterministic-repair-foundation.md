
# ADR 002 - Deterministic Repair Foundation

## Status

Accepted

## Date

2026-12-30

## Context

The self-healing platform must analyze software failures
and verify proposed repairs safely before introducing
AI-generated patches.

AI-generated output cannot be trusted without independent
validation and test execution.

## Decision

Implement a deterministic Python foundation consisting of:

- Structured failure parsing.
- Normalized failure fingerprints.
- Rule-based failure classification.
- AST-based source analysis.
- Strict patch validation.
- Isolated Docker test execution.
- Baseline and post-patch verification.

All repairs must reproduce the original failure before
applying a patch.

Patches must pass safety validation before application.

Ground truth labels must remain separate from classifier
inputs and be used only for evaluation.

## Alternatives Considered

1. Direct LLM-based failure analysis and repair.
2. Executing patches directly in the original repository.
3. Running untrusted tests directly on the host machine.

These alternatives were rejected for the initial stage
because they provide weaker control and isolation.

## Consequences

### Benefits

- Predictable and testable behavior.
- Reduced risk of unauthorized file changes.
- Reproducible failure investigation.
- Independent verification of proposed repairs.
- Clear foundation for future AI integration.

### Limitations

- Rule-based classification has limited coverage.
- Manual patch creation is required.
- Docker isolation is not an absolute security boundary.
- Additional security controls and human approval are
  required before processing arbitrary AI-generated code.
