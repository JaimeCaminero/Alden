# ALDEN Architecture Decision Records

Create an ADR before implementing a material decision that is expensive to
reverse or shapes a later milestone. Use filenames such as
`0001-python-and-package-manager.md`.

## Milestone 0 decisions

All required decisions are accepted. See ADRs 0001–0011 in this directory.

## Milestone 1 decisions

12. [0012 — Runtime LLM local](0012-local-llm-runtime.md)

## Milestone 2 decisions

13. [0013 — Evaluación aislada de runtimes de voz](0013-voice-runtime-evaluation.md)
14. [0014 — Estilo conversacional y prosodia TTS](0014-conversational-style-and-prosody.md)

## Decisions to make before later milestones

These do not block Milestone 0 but should be resolved before their related
capabilities are implemented:

1. Target operating system, CPU/GPU, RAM, and expected availability of a CUDA-
   capable NVIDIA GPU. This determines local model and Faster-Whisper sizing.
2. Local LLM runtime and model strategy; optional cloud-provider policy; and
   privacy/offline fallback expectations.
3. TTS engine, supported languages/voices, licensing, and acceptable voice
   latency/quality trade-off.
4. Voice interaction model: push-to-talk versus always-listening, interruption
   (barge-in) behavior, audio devices, and target languages.
5. Internet search provider, credentials/budget, result attribution policy, and
   whether browsing is enabled by default or only on request.
6. Initial MCP servers, trust boundary, credential storage, and per-server
   permission/confirmation policy.
7. Supported task types, scheduling/background-execution model, and the actions
   that always require explicit confirmation.

## ADR template

```md
# ADR NNNN: Title

**Status:** Proposed | Accepted | Superseded
**Date:** YYYY-MM-DD

## Context

What requirement or constraint makes this decision necessary?

## Decision

State the chosen approach precisely.

## Alternatives considered

- Alternative — benefits, drawbacks, and why it was not selected.

## Consequences

Positive, negative, operational, security, and migration consequences.

## Validation

How the choice will be tested or revisited.
```
