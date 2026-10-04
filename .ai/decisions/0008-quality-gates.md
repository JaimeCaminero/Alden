# ADR 0008: Quality gates

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Use Ruff for formatting and linting, mypy for pragmatic type checks, and pytest
for tests. CI requires these checks to pass but has no initial global coverage
threshold. New behavior needs targeted tests; coverage is reported only.
