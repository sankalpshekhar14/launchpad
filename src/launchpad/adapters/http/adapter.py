from typing import Any

from fastapi import FastAPI

from launchpad.core.capability import Capability


class HttpAdapter:
    """Wraps a Capability class as a FastAPI application.

    Uses the capability's declared InputT/OutputT Pydantic models as the
    request/response schema — no runtime signature introspection needed.
    """

    def __init__(self, capability_cls: type[Capability]) -> None:  # type: ignore[type-arg]
        self._cls = capability_cls
        self._app = self._build_app()

    @property
    def app(self) -> FastAPI:
        return self._app

    def serve(self, host: str = "0.0.0.0", port: int = 8080) -> None:
        try:
            import uvicorn
        except ImportError as e:
            raise ImportError(
                "uvicorn is required for the HTTP adapter. "
                "Install it with: pip install 'launchpad-ai[http]'"
            ) from e
        uvicorn.run(self._app, host=host, port=port)

    def _build_app(self) -> FastAPI:
        meta = self._cls.meta
        input_model = self._cls.input_type()
        output_model = self._cls.output_type()
        cap_instance = self._cls()

        app = FastAPI(
            title=meta.name,
            description=meta.description or f"Launchpad HTTP adapter for {meta.name}",
            version=meta.version,
        )

        @app.get("/health")
        async def health() -> dict[str, str]:
            return {"status": "ok", "capability": meta.name, "version": meta.version}

        # Inject concrete model classes so FastAPI resolves the schema correctly.
        async def run(body: Any) -> Any:
            result = await cap_instance.arun(body)
            return result

        run.__annotations__["body"] = input_model
        run.__annotations__["return"] = output_model
        route = f"/{meta.name}"
        app.add_api_route(route, run, methods=["POST"], summary=f"Run {meta.name}")

        return app
