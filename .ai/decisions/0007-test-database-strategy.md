# ADR 0007: Test database strategy

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Use pytest for all tests. Unit and API tests must not require PostgreSQL.
Integration and migration tests use an ephemeral PostgreSQL container through
testcontainers, with Docker Desktop available locally and in CI.
