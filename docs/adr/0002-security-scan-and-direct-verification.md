# ADR 0002: Security Scan, Direct Verification, and CLI

## Status

Accepted

## Context

Milestone 1 (ADR 0001) shipped a real but narrow core: the only entry point
was `verify(prompt=...)`, which routes through an LLM adapter — and the only
adapter was the deterministic `MockAdapter`, which ignores the prompt and
returns a fixed template. Three usefulness gaps followed directly:

1. There was no way to verify code the caller *already has* (pasted from
   Claude, Copilot, a teammate) — the single most common real-world use case
   implied by the spec's framing.
2. `security_scan` was permanently marked `SKIPPED_NOT_IMPLEMENTED`, even
   though `bandit` performs *static* analysis — it never executes the code
   it scans, so it does not need the sandbox later milestones will build for
   *executing* untrusted code.
3. There was no CLI: the library couldn't be used from a terminal, CI step,
   or pre-commit hook.

## Decision

- **`verify_code(code, ...)`** joins `verify()` as a second public entry
  point. It wraps the caller's code in a new `PassthroughAdapter` (a real
  adapter, not a test double — it lives in `realdeal.adapters`) and runs the
  identical pipeline via `run_pipeline`'s `adapter_override` parameter,
  which is hereby promoted from "test seam" to documented extension point.
  `verify_code` has no `llm` or `retries` parameters: nothing generates new
  output, so retrying identical input would be a no-op by construction.
  `PassthroughAdapter` is deliberately *not* registered in `get_adapter()`'s
  alias map — it requires the code at construction time, which the
  string-keyed factory cannot supply.
- **`security_scan` is now a real pipeline stage** backed by `bandit`,
  promoted out of the skipped list. The code under verification is written
  to a temp file (bandit scans files, not stdin), scanned with
  `bandit -f json -q`, and the temp file is always removed. Findings are
  classified like ruff violations: `MEDIUM`/`HIGH` severity → error-tier,
  `LOW` → warning-tier, using the same `{error_count, warning_count,
  violations}` data shape so the confidence engine treats lint and security
  results uniformly. Weight: 2.0 (same tier as syntax — safety matters).
  Like lint — and unlike a syntax error — security findings lower the
  confidence score rather than hard-blocking `SUCCEEDED`; with weight 2.0,
  any error-tier finding alone drops the score below the 0.75 threshold
  anyway. `bandit` moves from dev-only to core dependencies for the same
  reason `ruff` already had: it is now a functional runtime dependency of
  the shipped pipeline.
- **A `realdeal` console script** (`realdeal verify PROMPT`, `realdeal check
  PATH` with `-` for stdin) built on argparse — no new dependency. It prints
  a human-readable summary from the new `realdeal.reporting.render_report()`
  (making the spec's "Reporting" responsibility an explicit artifact, not
  just a pydantic model) and exits `0`/`1` on success/failure so it composes
  with CI and pre-commit. Exit `2` signals usage errors (missing file).

## Consequences

- The most common real use case — "here's code an AI wrote, is it legit?" —
  now works, from Python (`verify_code`) and from a terminal
  (`realdeal check`).
- Insecure code (e.g. `shell=True` subprocess calls, `eval`) genuinely
  fails verification today, with the findings recorded in the report.
- The skipped-stage list shrinks to what truly needs future infrastructure:
  sandbox execution and unit tests (Milestone 4 — these *execute* code),
  fact/citation/consistency verification (Milestone 6 — these need external
  knowledge).

## Alternatives Considered / Non-Goals

- **A real Anthropic/Claude adapter**: still deferred. `verify_code`
  addresses the verification need without network calls or API-key
  handling; a real adapter (sync/async design, key management, model
  selection) is a separable piece of work.
- **Retry-with-feedback** (feeding failure details back to the LLM on
  retry): meaningless while all shipped adapters are deterministic —
  retrying produces byte-identical output. Deferred until a real adapter
  exists to consume it.
- **JSON/YAML/SQL/shell verification**: a meaningfully large expansion
  (per-format parsers and linters); future pass.
- **Hard-blocking on any security finding**: kept score-based for
  consistency with the lint precedent; revisit with real usage signal.
