# realdeal

**Never trust the model. Verify everything.**

`realdeal` is a verification framework for AI-generated output: hand it
code — from Claude, Copilot, any LLM, or a teammate — and it tells you
whether the code is syntax-valid, lint-clean, and free of security red
flags, with a typed report and a 0-1 confidence score. Usable as a Python
library or a CLI that composes with CI and pre-commit.

This repository implements the early milestones of the 10-milestone roadmap
in [`REALDEAL_SPEC.md`](./REALDEAL_SPEC.md). See
[`docs/architecture.md`](./docs/architecture.md) for the full target
architecture and what's implemented so far, and the ADRs
([0001](./docs/adr/0001-milestone-1-pure-python-core.md),
[0002](./docs/adr/0002-security-scan-and-direct-verification.md)) for the
scoping decisions.

## Installation

```bash
uv add realdeal
# or
pip install realdeal
```

(Not yet published to PyPI — that's Milestone 10. Install from source for now: see Development below.)

## Usage

### Verify code you already have

The most common case: an AI (or a teammate) gave you code, and you want to
know if it's legit — syntax-valid, lint-clean, and free of security
red flags — before you run it.

```python
from realdeal import verify_code

report = verify_code(open("generated_app.py").read())

print(report.succeeded)  # False if anything real was found
print(report.confidence_score)  # 0.0 - 1.0
for step in report.attempts[0].steps:
    print(step.name, step.status.value, step.detail)
```

Insecure code genuinely fails — e.g. `subprocess.call(cmd, shell=True)` is
flagged by the bandit-backed security scan and drops the verification below
the confidence threshold.

### From the command line

```bash
realdeal check generated_app.py        # verify a file
cat snippet.py | realdeal check -      # verify stdin
realdeal verify "Write a Flask app"    # generate via an adapter, then verify
```

`realdeal check` exits `0` on success and `1` on failure, so it drops
straight into CI jobs and pre-commit hooks. A readable report is printed
either way:

```
realdeal verification: FAILED
  input:            snippet.py
  final state:      FAILED
  confidence score: 0.58
  ...
    [PASS] syntax_check: Code parsed successfully via ast.parse
    [FAIL] security_scan: bandit reported 2 security finding(s)
```

### Generate-and-verify

```python
from realdeal import verify

result = verify(
    prompt="Write a Flask app",
    llm="claude",
    run_tests=True,
    verify_facts=True,
    verify_citations=True,
    retries=3,
)

print(result.succeeded)  # True
print(result.final_state)  # VerificationState.SUCCEEDED
print(result.confidence_score)  # 1.0
print(result.warnings)
# ["llm='claude' requested but no real Anthropic adapter is implemented in
#   this milestone; using deterministic MockAdapter."]
```

`result` is a fully typed `VerificationReport` (pydantic model) with the
complete attempt history, per-step results, and confidence score.

## Implementation status

`verify()`'s signature matches the spec exactly, including flags for
checks not implemented yet. Requesting an unimplemented check never raises
or silently no-ops — it's recorded honestly as a `skipped_not_implemented`
step in every attempt, plus a note in `result.warnings` where relevant.

| Pipeline stage | Status |
|---|---|
| Parse Request | Implemented |
| Build Verification Plan | Implemented |
| Execute LLM | Implemented (`MockAdapter` and `PassthroughAdapter`; `llm="claude"` maps to the mock with a warning — no real Anthropic adapter yet) |
| Validate Output (syntax) | Implemented (`ast.parse`) |
| Static Analysis (lint) | Implemented (`ruff check`) |
| Security Scan (of verified code) | Implemented (`bandit` — static analysis, no code execution) |
| Sandbox Execution | Not yet implemented — target: Milestone 4 |
| Unit Tests | Not yet implemented — target: Milestone 4 |
| Fact Verification | Not yet implemented — target: Milestone 6 |
| Citation Verification | Not yet implemented — target: Milestone 6 |
| Consistency Check | Not yet implemented — target: Milestone 6 |
| Confidence Score | Implemented (simple weighted Python formula — Rust engine lands Milestone 5) |
| Retry | Implemented |

See [`docs/architecture.md`](./docs/architecture.md) for diagrams and the
module-to-responsibility map.

## Development

```bash
uv sync --all-extras
uv run pytest              # tests + coverage gate (>= 95%)
uv run ruff check .        # lint
uv run ruff format --check .
uv run mypy src            # type check
uv run bandit -c pyproject.toml -r src/realdeal   # security scan of realdeal's own source
```

## Versioning

Semantic versioning. Currently pre-1.0 (`0.1.0`): the public API and
`VerificationReport` schema are expected to grow across Milestones 2-10.
`1.0.0` is reserved for a stable release once the roadmap's core milestones
land.

## License

MIT — see [`LICENSE`](./LICENSE).
