
# ADR-001: Use In-Memory Storage for ShopLite

## Date

2026-12-29

## Status

Accepted

## Context

ShopLite is a demo application designed to generate reproducible
software failures for the Self-Healing Platform.

A database would introduce additional infrastructure and complexity
that is not required for the initial application.

## Decision

Use a Python dictionary for order storage and UUID-based order IDs.

Keep order management, data validation, pricing calculations,
and API routes in separate modules.

## Reasons

- Simple application setup.
- Faster automated test execution.
- Easy reproduction of software bugs.
- No external database dependency.
- Easy test data isolation.

## Consequences

- Orders are not persisted across application restarts.
- Storage is not shared between multiple worker processes.
- The application is not intended for production e-commerce usage.

## Alternatives Considered

- SQLite
- PostgreSQL
- JSON file-based storage

Database integration will be considered separately for the main
Self-Healing Platform.
