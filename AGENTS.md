# AGENTS.md — Launchpad

This file provides guidance for AI agents (Claude Code, CI bots, automated reviewers) working in this repository.

## Repository Purpose

Launchpad is an Enterprise AI Capability SDK. It provides the infrastructure layer that turns AI/ML research code into production-ready capabilities with typed Pydantic contracts, exposed through pluggable delivery adapters (HTTP, gRPC, async queues).

## Codebase Layout

```
src/launchpad/
├── core/          # Capability[I,O] base class and @capability decorator
├── adapters/      # http/ (FastAPI) — one folder per adapter
├── pipeline/      # Sequential and parallel capability composition
├── observability/ # Structured logging, OpenTelemetry tracing, eval hooks
└── config/        # Prompt versioning, model routing, runtime config
examples/          # One folder per pattern, self-contained and runnable
tests/             # Unit tests mirror src/ layout; integration tests in tests/integration/
```

## Key Conventions

### Capabilities

- Every capability extends `Capability[InputModel, OutputModel]` where both are Pydantic `BaseModel` subclasses.
- `run(self, input: InputT) -> OutputT` — one model in, one model out. No `**kwargs`, no bare dicts.
- `@capability(name=..., version=...)` attaches `CapabilityMeta` to the class. There is no global registry in 0.1 — the decorator only sets metadata.
- `input_type()` and `output_type()` classmethods resolve the concrete types from `__orig_bases__`. Adapters use these — do not change this mechanism without updating all adapters.
- Capabilities must be stateless; all state lives in config or external stores.
- Capability names are `kebab-case`; Python class names are `PascalCase`.

### Adapters

- Adapters are thin — they translate transport protocol to/from the capability's `InputT`/`OutputT` models.
- No business logic in adapters. Validation is Pydantic's job.
- Each adapter lives in `src/launchpad/adapters/<name>/` with its own `__init__.py`.
- The HTTP adapter (`HttpAdapter`) uses `input_type()` / `output_type()` directly as FastAPI request/response schemas, and derives the route path from `meta.name`. Follow the same pattern for new adapters.

### Testing

- Unit tests use `pytest`; run with `pytest tests/`.
- Integration tests require env vars defined in `.env.example`; skip gracefully if absent.
- Every capability must have at least one test covering the happy path and one covering invalid input (expect a `ValidationError`).
- Adapter tests use `fastapi.testclient.TestClient` — no real server needed.

### Examples

- Each example in `examples/` must be runnable with `python examples/<name>/main.py`.
- Examples must not import from `tests/`.
- Keep examples self-contained.

## Working in This Repo

**Adding a new capability:**
1. Create `src/launchpad/capabilities/<name>.py`
2. Define `class <Name>Input(BaseModel)` and `class <Name>Output(BaseModel)`
3. Subclass `Capability[<Name>Input, <Name>Output]`, implement `run()`
4. Decorate with `@capability(name="...", version="1.0")`
5. Add a runnable example under `examples/<name>/`
6. Add tests under `tests/capabilities/test_<name>.py`

**Adding a new adapter:**
1. Create `src/launchpad/adapters/<name>/`
2. Read `capability_cls.input_type()` and `capability_cls.output_type()` for schemas
3. Read `capability_cls.meta.name` for route/endpoint naming
4. Add integration test

## Dependencies

Runtime deps: `pyproject.toml` → `[project.dependencies]`
Optional adapter deps: `[project.optional-dependencies]` — `http`, `grpc`, `queue`, `anthropic`, `opentelemetry`
Dev/test deps: `[dependency-groups]` → `dev`

Install for development: `pip install -e '.[http]'`

## Environment

Copy `.env.example` to `.env` for local development. Never commit `.env`.
