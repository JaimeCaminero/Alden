# ADR 0009: Continuous integration

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Use GitHub Actions for formatting verification, linting, type checks, and all
tests on pull requests and pushes to `main`. Protect `main` by requiring CI
before merge once the private remote repository exists.
