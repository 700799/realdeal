# realdeal Architecture

This document tracks realdeal's architecture as it evolves across
milestones. `REALDEAL_SPEC.md` (the project's constitution) is never
mutated to reflect implementation progress — this file is the "update all
diagrams whenever architecture changes" mechanism instead.

## Target Architecture (full spec, all milestones)

Reproduced verbatim from `REALDEAL_SPEC.md`.

### ASCII Data Flow

```
                     User
                      |
                      v
              +----------------+
              |  Claude / LLM  |
              +----------------+
                      |
                      v
            +--------------------+
            |   realdeal.verify  |
            +--------------------+
                      |
          +-----------+------------+
          |           |            |
          v           v            v
     Syntax      Fact Check    Tool Verify
          |           |            |
          +-----------+------------+
                      |
                      v
              Confidence Engine
                      |
              +-------+-------+
              |               |
            Retry          Accept
```

### Program Flow

```
verify()
 |
 +--> Parse Request
 +--> Build Verification Plan
 +--> Execute LLM
 +--> Validate Output
 +--> Static Analysis
 +--> Sandbox Execution
 +--> Unit Tests
 +--> Security Scan
 +--> Fact Verification
 +--> Citation Verification
 +--> Consistency Check
 +--> Confidence Score
 +--> Retry?
 +--> Return Report
```

### Verification State Machine

```
INITIALIZED
      |
      v
PLANNING
      |
      v
EXECUTING
      |
      v
VERIFYING
   |      |
   |      +--> FAILED
   |
 RETRYING
   |
   v
VERIFYING
   |
   +--> SUCCEEDED
```

## Current Implemented State

The current implementation is pure Python — no Rust/plugins/sandbox/
fact-checking yet. Every stage below runs for real, or is recorded as an
honest `SKIPPED_NOT_IMPLEMENTED` step — nothing is silently dropped.

There are two entry points into the same pipeline:

- `verify(prompt, ...)` — generate output via an LLM adapter, then verify it.
- `verify_code(code, ...)` — verify code the caller already has (no LLM
  call; the code is wrapped in a `PassthroughAdapter` and run through the
  identical pipeline with `retries=0`).
- `realdeal` CLI — `realdeal verify PROMPT` and `realdeal check PATH`
  (`-` for stdin) wrap the two entry points; exit code 0/1 mirrors
  `report.succeeded`.

```
verify() / verify_code()
 |
 +--> Parse Request                    [RUNS]  (pydantic VerificationRequest)
 +--> Build Verification Plan          [RUNS]  (pipeline.build_plan)
 +--> Execute LLM                      [RUNS]  (MockAdapter or PassthroughAdapter;
 |                                              "claude" -> mock + warning)
 +--> Validate Output (syntax)         [RUNS]  (ast.parse)
 +--> Static Analysis (lint)           [RUNS]  (ruff check, subprocess)
 +--> Security Scan                    [RUNS]  (bandit, static analysis via temp file -
 |                                              no code execution, so no sandbox needed)
 +--> Sandbox Execution                [SKIPPED - target: Milestone 4]
 +--> Unit Tests                       [SKIPPED - target: Milestone 4]
 +--> Fact Verification                [SKIPPED - target: Milestone 6]
 +--> Citation Verification            [SKIPPED - target: Milestone 6]
 +--> Consistency Check                [SKIPPED - target: Milestone 6]
 +--> Confidence Score                 [RUNS]  (confidence.compute_confidence,
 |                                              Python weighted formula -
 |                                              Rust engine lands Milestone 5)
 +--> Retry?                           [RUNS]  (pipeline.run_pipeline retry loop;
 |                                              retries=0 for verify_code)
 +--> Return Report                    [RUNS]  (typed VerificationReport;
                                                reporting.render_report for humans)
```

### State Machine — Implementation Detail

The spec's compact `RETRYING -> VERIFYING` notation is expanded: a retry
means re-invoking the LLM adapter, which is logically the `EXECUTING`
step. The implemented state machine (`realdeal.state_machine`) therefore
enforces:

```
INITIALIZED -> PLANNING -> EXECUTING -> VERIFYING
                                            |
                              +-------------+-------------+
                              |             |             |
                              v             v             v
                          SUCCEEDED      FAILED       RETRYING
                                                            |
                                                            v
                                                       EXECUTING -> VERIFYING (loop)
```

`FAILED` and `SUCCEEDED` are terminal. All other transitions not shown are
rejected by `VerificationStateMachine.transition` with an
`InvalidTransitionError`.

## Module-to-Responsibility Map

| Module | Responsibility | Future milestone owner |
|---|---|---|
| `realdeal.models` | Typed request/plan/report schema | Grows fields across milestones; schema stable |
| `realdeal.state_machine` | Verification state machine | Stable |
| `realdeal.adapters` | LLM adapter protocol + registry (`MockAdapter`, `PassthroughAdapter`) | Milestone: real Anthropic adapter |
| `realdeal.validation` | ast/ruff/bandit checks | Milestone 2: tree-sitter-backed parsing (Rust) alongside this |
| `realdeal.confidence` | Confidence scoring | Milestone 5: Rust confidence engine replaces the formula |
| `realdeal.pipeline` | Orchestration, retry loop, plan building | Milestone 3/4: plugin steps, sandbox steps plug in here |
| `realdeal.api` | Public `verify()` / `verify_code()` | Stable signature per spec |
| `realdeal.reporting` | Human-readable report rendering | Stable |
| `realdeal.cli` | `realdeal` console script (`verify` / `check`) | Grows subcommands with future stages |

## Confidence Formula

`compute_confidence` (see `src/realdeal/confidence.py`) is a pure,
deterministic function over the steps that actually ran for one attempt:

| Step | Weight |
|---|---|
| `execute_llm` | 1.0 |
| `syntax_check` | 2.0 |
| `lint_check` | 1.5 (full credit if zero violations; 0.5 credit if only warning-tier ruff codes; zero if any error-tier code) |
| `security_scan` | 2.0 (full credit if zero findings; 0.5 credit if only LOW-severity bandit findings; zero if any MEDIUM/HIGH finding) |

`score = sum(earned weight) / sum(weight of steps that ran)`. Steps with
status `SKIPPED_NOT_IMPLEMENTED` are excluded entirely from both sides of
the ratio.
