# ADR 0003: Database migrations

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Use Alembic with SQLAlchemy. Migrations are append-only reviewed files and run
through a documented command in development and CI. The service never applies
migrations automatically at startup.
