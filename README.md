# realdeal

**Never trust the model. Verify everything.**

`realdeal` is a verification framework for AI-generated output. This
repository implements **Milestone 1** of the 10-milestone roadmap in
[`REALDEAL_SPEC.md`](./REALDEAL_SPEC.md): a real, fully-tested, pure-Python
core verifier. See [`docs/architecture.md`](./docs/architecture.md) for the
full target architecture and what's implemented so far, and
[`docs/adr/0001-milestone-1-pure-python-core.md`](./docs/adr/0001-milestone-1-pure-python-core.md)
for why this milestone is scoped the way it is.

## Installation

```bash
uv add realdeal
# or
pip install realdeal
```

(Not yet published to PyPI — that's Milestone 10. Install from source for now: see Development below.)

## Usage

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

## Milestone 1 status

`verify()`'s signature matches the spec exactly, including flags for
checks not implemented yet. Requesting an unimplemented check never raises
or silently no-ops — it's recorded honestly as a `skipped_not_implemented`
step in every attempt, plus a note in `result.warnings` where relevant.

| Pipeline stage | Status |
|---|---|
| Parse Request | Implemented |
| Build Verification Plan | Implemented |
| Execute LLM | Implemented (deterministic `MockAdapter` only — `llm="claude"` maps to it with a warning) |
| Validate Output (syntax) | Implemented (`ast.parse`) |
| Static Analysis (lint) | Implemented (`ruff check`) |
| Sandbox Execution | Not yet implemented — target: Milestone 4 |
| Unit Tests | Not yet implemented — target: Milestone 4 |
| Security Scan (of generated output) | Not yet implemented — target: Milestone 4 |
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
