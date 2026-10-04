# ADR 0002: PostgreSQL local development

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Use the PostgreSQL 18 stable release line in Docker Compose. Docker Desktop is
the required local runtime; native PostgreSQL installation is unsupported.
Compose owns a named database volume. Pin the exact image patch during setup.
