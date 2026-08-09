# AGENTS.md — Launchpad

This file provides guidance for AI agents (Claude Code, CI bots, automated reviewers) working in this repository.

## Repository Purpose

Launchpad is an Enterprise AI Capability SDK. It provides the infrastructure layer that turns AI/ML research code into production-ready capabilities with typed Pydantic contracts, exposed through pluggable delivery adapters (HTTP, MCP, gRPC, async queues) and configured via a manifest YAML.

## Codebase Layout

```
src/launchpad/
├── core/          # Capability[I,O] base class and @capability decorator
├── adapters/
│   ├── http/      # HttpAdapter — FastAPI
│   └── mcp/       # McpAdapter — FastMCP (Model Context Protocol)
├── config/        # ManifestConfig, per-adapter interface configs
├── observability/ # JsonFormatter, get_capability_logger, EvalHook, EvalContext
└── pipeline/      # Capability composition (stub)
examples/          # One folder per pattern, self-contained and runnable
tests/
├── adapters/      # HTTP and MCP adapter tests
├── capabilities/  # Capability unit tests
├── observability/ # Logging and eval hook tests
└── integration/   # Integration tests (require env vars)
```

## Key Conventions

### Capabilities

- Every capability extends `Capability[InputModel, OutputModel]` where both are Pydantic `BaseModel` subclasses.
- `run(self, input: InputT) -> OutputT` — one model in, one model out. No `**kwargs`, no bare dicts.
- `@capability(name=..., version=...)` attaches `CapabilityMeta` to the class. There is no global registry — the decorator only sets metadata.
- `input_type()` and `output_type()` classmethods resolve concrete types from `__orig_bases__`. Adapters use these — do not change this mechanism without updating all adapters.
- Capability names are `kebab-case`; Python class names are `PascalCase`.
- Capabilities must be stateless; all state lives in config or external stores.
- Set `log_io = False` on a capability class to suppress input/output payload logging for sensitive data.
- Register `EvalHook` instances on `MyCapability.eval_hooks` to receive every successful result.

### Adapters

- Adapters are thin — they translate transport protocol to/from the capability's `InputT`/`OutputT` models.
- No business logic in adapters. Validation is Pydantic's job.
- Each adapter lives in `src/launchpad/adapters/<name>/` with its own `__init__.py`.
- All adapters accept an optional `ManifestConfig` in their constructor and expose a `from_manifest(capability_cls, path)` classmethod.
- `enabled: false` in the manifest must raise `ValueError` at construction time — check this in `__init__`, not only in `from_manifest`.
- When adding a new adapter: add a corresponding `<Name>InterfaceConfig` in `src/launchpad/config/manifest.py` and register it under `InterfacesConfig`.

### Manifest

- Schema: `metadata.version` + `spec.interfaces.<adapter-name>`.
- Each interface config has an `enabled` flag. Default for optional adapters (mcp, grpc, queue) is `enabled: false`.
- `ManifestConfig.from_file(path)` loads a YAML file — requires `pyyaml` (core dep).
- Add new adapter config blocks to `InterfacesConfig` and export from `src/launchpad/config/__init__.py`.

### Observability

- Logging is automatic — `Capability.arun` emits `capability.run.start`, `capability.run.success`, `capability.run.error` via stdlib `logging`.
- Logger name pattern: `launchpad.capability.<capability-name>`.
- `JsonFormatter` in `src/launchpad/observability/logging.py` — attach to any handler for machine-readable output.
- `EvalHook` / `EvalContext` in `src/launchpad/observability/eval.py` — hooks fire after success only, never on errors. Implement `on_run(ctx)` for sync or `aon_run(ctx)` for async.

### Testing

- Unit tests use `pytest`; run with `pytest tests/`.
- Async tests use `pytest-asyncio` with `asyncio_mode = "auto"`.
- Do not use `caplog` for async logging tests — use a `logging.Handler` subclass directly (see `tests/observability/test_logging.py`).
- Adapter tests use `fastapi.testclient.TestClient` for HTTP — no real server needed.
- MCP adapter tests use `adapter.server.list_tools()` and `adapter.server.call_tool()` directly.
- Every capability must have at least one test covering the happy path and one covering invalid input (expect a `ValidationError`).

### Examples

- Each example in `examples/` must be runnable with `python examples/<name>/main.py`.
- Each example should have a `launchpad.yml` alongside `main.py`.
- Examples must not import from `tests/`.

## Working in This Repo

**Adding a new capability:**
1. Create `src/launchpad/capabilities/<name>.py`
2. Define `class <Name>Input(BaseModel)` and `class <Name>Output(BaseModel)`
3. Subclass `Capability[<Name>Input, <Name>Output]`, implement `run()`
4. Decorate with `@capability(name="...", version="1.0")`
5. Add a runnable example under `examples/<name>/` with a `launchpad.yml`
6. Add tests under `tests/capabilities/test_<name>.py`

**Adding a new adapter:**
1. Create `src/launchpad/adapters/<name>/adapter.py` and `__init__.py`
2. Add `<Name>InterfaceConfig(enabled=False, ...)` to `src/launchpad/config/manifest.py`
3. Register it in `InterfacesConfig` and export from `src/launchpad/config/__init__.py`
4. Read `capability_cls.input_type()` and `capability_cls.output_type()` for schemas
5. Read `capability_cls.meta.name` for tool/route/endpoint naming
6. Add `from_manifest` classmethod and enforce `enabled` check in `__init__`
7. Add optional dep under `[project.optional-dependencies]` in `pyproject.toml`
8. Add tests under `tests/adapters/test_<name>_adapter.py`

## Dependencies

- Core: `pydantic>=2.0`, `typer>=0.12`, `rich>=13.0`, `pyyaml>=6.0`
- Optional `[http]`: `fastapi>=0.111`, `uvicorn[standard]>=0.30`
- Optional `[mcp]`: `mcp>=1.0`
- Dev: `pytest`, `pytest-asyncio`, `pytest-cov`, `httpx`, `ruff`, `mypy`

Install for development: `pip install -e '.[http,mcp]'`

## Environment

Copy `.env.example` to `.env` for local development. Never commit `.env`.
