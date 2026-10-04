# ADR 0006: API contract

**Status:** Accepted  
**Date:** 2026-10-04

## Decision

Version public endpoints below `/api/v1`; retain `/health/live` and
`/health/ready` as unversioned operational endpoints. Return errors as
`application/problem+json` using RFC 9457 fields plus a request-ID extension.
