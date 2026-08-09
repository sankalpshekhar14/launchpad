from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI

from launchpad.config.manifest import HttpInterfaceConfig, ManifestConfig
from launchpad.core.capability import Capability


class HttpAdapter:
    """Wraps a Capability class as a FastAPI application.

    Uses the capability's declared InputT/OutputT Pydantic models as the
    request/response schema — no runtime signature introspection needed.
    """

    def __init__(
        self,
        capability_cls: type[Capability],  # type: ignore[type-arg]
        config: ManifestConfig | None = None,
    ) -> None:
        self._cls = capability_cls
        self._config: ManifestConfig = config or ManifestConfig()
        self._http: HttpInterfaceConfig = self._config.spec.interfaces.http
        if not self._http.enabled:
            raise ValueError("HTTP interface is disabled in the manifest.")
        self._app = self._build_app()

    @classmethod
    def from_manifest(
        cls,
        capability_cls: type[Capability],  # type: ignore[type-arg]
        path: str | Path,
    ) -> HttpAdapter:
        config = ManifestConfig.from_file(path)
        return cls(capability_cls, config)

    @property
    def app(self) -> FastAPI:
        return self._app

    def serve(self) -> None:
        try:
            import uvicorn
        except ImportError as e:
            raise ImportError(
                "uvicorn is required for the HTTP adapter. "
                "Install it with: pip install 'launchpad-ai[http]'"
            ) from e
        uvicorn.run(self._app, host=self._http.host, port=self._http.port)

    def _build_app(self) -> FastAPI:
        meta = self._cls.meta
        input_model = self._cls.input_type()
        output_model = self._cls.output_type()
        cap_instance = self._cls()
        prefix = self._http.route_prefix.rstrip("/")

        app = FastAPI(
            title=meta.name,
            description=meta.description or f"Launchpad HTTP adapter for {meta.name}",
            version=meta.version,
        )

        if self._http.cors is not None:
            from fastapi.middleware.cors import CORSMiddleware

            cors = self._http.cors
            app.add_middleware(
                CORSMiddleware,
                allow_origins=cors.origins,
                allow_credentials=cors.allow_credentials,
                allow_methods=cors.allow_methods,
                allow_headers=cors.allow_headers,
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
        route = f"{prefix}/{meta.name}"
        app.add_api_route(route, run, methods=["POST"], summary=f"Run {meta.name}")

        return app
