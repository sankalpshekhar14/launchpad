from __future__ import annotations

from pathlib import Path
from typing import Any

from launchpad.config.manifest import ManifestConfig, McpInterfaceConfig
from launchpad.core.capability import Capability


class McpAdapter:
    """Wraps a Capability as a FastMCP server.

    The capability's name becomes the tool name, its description becomes the
    tool description, and its InputT/OutputT Pydantic models define the tool's
    input/output schema.
    """

    def __init__(
        self,
        capability_cls: type[Capability],  # type: ignore[type-arg]
        config: ManifestConfig | None = None,
    ) -> None:
        self._cls = capability_cls
        self._config: ManifestConfig = config or ManifestConfig()
        self._mcp: McpInterfaceConfig = self._config.spec.interfaces.mcp
        if not self._mcp.enabled:
            raise ValueError("MCP interface is disabled in the manifest.")
        self._server = self._build_server()

    @classmethod
    def from_manifest(
        cls,
        capability_cls: type[Capability],  # type: ignore[type-arg]
        path: str | Path,
    ) -> McpAdapter:
        return cls(capability_cls, ManifestConfig.from_file(path))

    @property
    def server(self) -> Any:
        return self._server

    def serve(self) -> None:
        transport = self._mcp.transport
        self._server.run(transport=transport)

    def _build_server(self) -> Any:
        try:
            from mcp.server.fastmcp import FastMCP
        except ImportError as e:
            raise ImportError(
                "mcp is required for the MCP adapter. "
                "Install it with: pip install 'launchpad-ai[mcp]'"
            ) from e

        meta = self._cls.meta
        input_model = self._cls.input_type()
        output_model = self._cls.output_type()
        cap_instance = self._cls()
        mcp_cfg = self._mcp

        server = FastMCP(
            name=meta.name,
            instructions=meta.description or f"Launchpad MCP adapter for {meta.name}",
            host=mcp_cfg.host,
            port=mcp_cfg.port,
        )

        async def run(input: Any) -> Any:
            return await cap_instance.arun(input)

        run.__annotations__["input"] = input_model
        run.__annotations__["return"] = output_model

        server.tool(name=meta.name, description=meta.description)(run)
        return server
