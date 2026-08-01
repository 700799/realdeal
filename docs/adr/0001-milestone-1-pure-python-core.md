# ADR 0001: Milestone 1 as a Pure-Python Core Verifier

## Status

Accepted

## Context

`REALDEAL_SPEC.md` is realdeal's constitution: a 10-milestone roadmap
culminating in a Rust+PyO3 hybrid package with a plugin SDK, sandboxed
execution, fact/citation verification, and a Rust-native confidence engine.

Milestone 1 must ship a real, usable core — a typed public API, a working
state machine, an honest (if limited) verification pipeline, and CI —
without depending on any later milestone's infrastructure. The repository
started empty; this ADR records the decisions made building that first
slice.

## Decision

- Ship a pure Python package (`uv` + `hatchling`), no Rust/PyO3/maturin yet.
- Implement exactly one `LLMAdapter`: a deterministic `MockAdapter`. No
  network calls, no real Anthropic adapter, in this milestone.
- Implement only `ast`-based syntax validation and `ruff`-based lint as the
  "Validate Output" / "Static Analysis" pipeline stages. No tree-sitter
  (explicitly a Rust responsibility per the spec), no sandbox execution, no
  unit-test execution. `bandit` is used only on realdeal's *own* source as
  project tooling, not yet as a pipeline stage over generated code.
- Every pipeline stage the spec calls for that isn't implemented yet
  (Sandbox Execution, Unit Tests, Security Scan, Fact/Citation/Consistency
  Verification) is represented explicitly as a `SKIPPED_NOT_IMPLEMENTED`
  step in every `VerificationReport` — never silently omitted, never faked
  as passing.
- `verify()`'s public signature exactly matches the spec, including
  `run_tests`/`verify_facts`/`verify_citations` defaulting to `True`.
  Requesting those flags does not raise or block execution — it's recorded
  honestly via `report.warnings` and per-step `SKIPPED_NOT_IMPLEMENTED`
  status, with the detail message distinguishing "requested but not
  implemented" from "not requested, not implemented" (see
  `pipeline._skipped_step_result`). This was the key tension to resolve:
  the spec's own usage example (`verify(prompt=..., llm="claude", ...)`)
  must run successfully today, without pretending unimplemented checks ran.
- `llm="claude"` (the spec's example and default) currently resolves to
  `MockAdapter` with an explicit warning appended to the report, so the
  documented usage example is runnable today without misrepresenting what
  happened.
- The confidence score is a simple, fully-documented weighted formula over
  only the checks that actually ran (see `confidence.py`) — not a
  statistical or ML model. This is a known, temporary stand-in for the Rust
  confidence engine planned for Milestone 5.
- The spec's compact retry notation (`VERIFYING -> RETRYING -> VERIFYING`)
  is expanded to `VERIFYING -> RETRYING -> EXECUTING -> VERIFYING` in the
  actual state machine, since a retry means re-invoking the LLM adapter,
  which is logically the `EXECUTING` step. See `docs/architecture.md` for
  the annotated diagram.

## Consequences

- Users calling `verify()` today get real signal on syntax/lint of
  LLM-generated Python, with full transparency about what wasn't checked.
- The module boundaries (`adapters/`, `validation/`, `confidence.py`,
  `pipeline.py`) are deliberately drawn so that Milestone 2 (Rust parsing/
  AST/hashing), Milestone 3 (plugin SDK), Milestone 4 (sandbox), and
  Milestone 5 (Rust confidence engine) can each replace one seam without
  touching the public API or `VerificationReport` schema.
- No placeholder code was introduced: every implemented step performs a
  real check; every unimplemented step is a real, typed, testable
  `SKIPPED_NOT_IMPLEMENTED` record rather than a stub function.
- Package version starts at `0.1.0` (pre-1.0 SemVer): the API and report
  schema are expected to grow across Milestones 2-10.

## Alternatives Considered

- **Raising `NotImplementedError`** when `run_tests`/`verify_facts`/
  `verify_citations` are `True`: rejected because it breaks the spec's own
  usage example on day one, and a caller cannot avoid it since those flags
  default to `True`.
- **Silently ignoring unimplemented flags** with no trace in the report:
  rejected as dishonest — it violates the "never trust the model, verify
  everything" ethos applied reflexively to realdeal's own reporting.
- **A statistical/ML confidence model** for Milestone 1: rejected as
  premature; a simple, auditable weighted formula is a more honest stand-in
  until the Rust confidence engine (Milestone 5) lands.
