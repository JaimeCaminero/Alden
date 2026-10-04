# ADR 0004: Configuration

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Use `pydantic-settings` with environment variables. Commit `.env.example` with
non-secret placeholders and ignore actual `.env` files. Require database
connection configuration; permit only safe documented development defaults.
