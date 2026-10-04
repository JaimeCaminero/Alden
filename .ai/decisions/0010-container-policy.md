# ADR 0010: Container policy

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Use Docker Compose locally. Build from an official, exact-version-pinned Python
3.14 slim image, run the service as non-root where practical, and build it both
locally and in CI. Update the base image only through reviewed maintenance work.
