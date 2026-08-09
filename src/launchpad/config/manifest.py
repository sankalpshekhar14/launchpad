from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class ManifestMetadata(BaseModel):
    version: str = "1.0"


class CorsConfig(BaseModel):
    origins: list[str] = ["*"]
    allow_credentials: bool = False
    allow_methods: list[str] = ["*"]
    allow_headers: list[str] = ["*"]


class HttpInterfaceConfig(BaseModel):
    enabled: bool = True
    host: str = "0.0.0.0"
    port: int = 8080
    route_prefix: str = ""
    cors: CorsConfig | None = None


class McpInterfaceConfig(BaseModel):
    enabled: bool = False
    transport: Literal["stdio", "sse", "streamable-http"] = "stdio"
    host: str = "0.0.0.0"
    port: int = 8000


class InterfacesConfig(BaseModel):
    http: HttpInterfaceConfig = Field(default_factory=HttpInterfaceConfig)
    mcp: McpInterfaceConfig = Field(default_factory=McpInterfaceConfig)


class SpecConfig(BaseModel):
    interfaces: InterfacesConfig = Field(default_factory=InterfacesConfig)


class ManifestConfig(BaseModel):
    metadata: ManifestMetadata = Field(default_factory=ManifestMetadata)
    spec: SpecConfig = Field(default_factory=SpecConfig)

    @classmethod
    def from_file(cls, path: str | Path) -> ManifestConfig:
        try:
            import yaml
        except ImportError as e:
            raise ImportError(
                "pyyaml is required to load a manifest. "
                "Install it with: pip install pyyaml"
            ) from e

        raw = Path(path).read_text()
        data = yaml.safe_load(raw) or {}
        return cls.model_validate(data)
