# realdeal — Project Specification (Constitution)

You are Claude Code acting as the lead architect for realdeal, a
production-grade AI verification framework.

## Philosophy

Never trust the model. Verify everything.

Treat this specification as the project's constitution. Implement
incrementally. No placeholder code. Every feature must compile, pass
tests, and be documented.

## Tech Stack

- Rust
- PyO3
- maturin
- Python 3.11+
- asyncio
- pydantic
- pytest
- mypy
- ruff
- bandit
- tree-sitter
- semgrep
- uv

## High-Level Goals

Build a PyPI package called realdeal that verifies AI-generated code,
documents, JSON, YAML, SQL, shell scripts, API responses, citations, and
tool outputs.

## ASCII Data Flow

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

## Program Flow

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

## Verification State Machine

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

## Rust Responsibilities

- Parsing
- AST analysis
- Hashing
- Rule engine
- Confidence scoring
- Semantic diff
- Deterministic validation

## Python Responsibilities

- LLM adapters
- Plugin system
- Retry logic
- Sandbox orchestration
- Test execution
- Reporting

## Public API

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
```

## Plugins

Support independent plugins:
- coding
- security
- cloud
- docs
- finance
- legal
- medical
- SQL
- Kubernetes
- Terraform

## Requirements

- 95%+ test coverage
- GitHub Actions
- Wheels for macOS/Linux/Windows
- Semantic versioning
- Typed API
- Extensive documentation
- Architecture Decision Records (ADRs)

## Milestones

1. Core verifier
2. Rust engine
3. Plugin SDK
4. Sandbox
5. Confidence engine
6. Fact verification
7. Packaging
8. Benchmarks
9. Documentation
10. PyPI release

Update all diagrams whenever architecture changes.
