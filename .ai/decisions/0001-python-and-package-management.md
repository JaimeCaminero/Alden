# ADR 0001: Python and package management

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Use Python 3.14.0 and `uv` for project, environment, lockfile, and Python
management. Declare `requires-python = ">=3.14,<3.15"` and lock exact
dependency versions in `uv.lock`. Patch updates are deliberate, reviewed
changes.

## Consequences

All dependencies must support Python 3.14. `uv` is a documented prerequisite.

## Current validation note

The foundation is validated with the local Python 3.14.0 installation. It is a
stable release and all current quality gates pass with it. Review and update to
a newer 3.14 patch release deliberately as part of future maintenance work.
