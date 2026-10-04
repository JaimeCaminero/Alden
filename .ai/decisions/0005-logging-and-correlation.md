# ADR 0005: Logging and correlation

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Emit JSON logs through Python standard logging. Accept a valid `X-Request-ID`
or generate one, return it in the response, and include it in lifecycle logs.
Log method, path, status, duration, and event, but not request bodies or secrets.
