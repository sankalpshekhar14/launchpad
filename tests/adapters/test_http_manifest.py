import textwrap
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from launchpad import Capability, capability
from launchpad.adapters.http import HttpAdapter
from launchpad.config import ManifestConfig


class PingInput(BaseModel):
    message: str


class PingOutput(BaseModel):
    message: str


@capability(name="ping", version="1.0")
class Ping(Capability[PingInput, PingOutput]):
    def run(self, input: PingInput) -> PingOutput:
        return PingOutput(message=input.message)


def _write_manifest(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "launchpad.yml"
    p.write_text(textwrap.dedent(content))
    return p


def test_from_manifest_defaults(tmp_path: Path) -> None:
    manifest = _write_manifest(tmp_path, "")
    adapter = HttpAdapter.from_manifest(Ping, manifest)
    assert adapter._config.spec.interfaces.http.port == 8080
    assert adapter._config.spec.interfaces.http.host == "0.0.0.0"
    assert adapter._config.metadata.version == "1.0"


def test_from_manifest_custom_port(tmp_path: Path) -> None:
    manifest = _write_manifest(
        tmp_path,
        """
        metadata:
          version: "2.0"
        spec:
          interfaces:
            http:
              enabled: true
              port: 9090
              host: 127.0.0.1
        """,
    )
    adapter = HttpAdapter.from_manifest(Ping, manifest)
    assert adapter._config.spec.interfaces.http.port == 9090
    assert adapter._config.spec.interfaces.http.host == "127.0.0.1"
    assert adapter._config.metadata.version == "2.0"


def test_from_manifest_route_prefix(tmp_path: Path) -> None:
    manifest = _write_manifest(
        tmp_path,
        """
        spec:
          interfaces:
            http:
              route_prefix: /v1
        """,
    )
    client = TestClient(HttpAdapter.from_manifest(Ping, manifest).app)
    resp = client.post("/v1/ping", json={"message": "hi"})
    assert resp.status_code == 200
    assert resp.json()["message"] == "hi"


def test_from_manifest_cors_enabled(tmp_path: Path) -> None:
    manifest = _write_manifest(
        tmp_path,
        """
        spec:
          interfaces:
            http:
              cors:
                origins: ["https://example.com"]
                allow_credentials: true
        """,
    )
    adapter = HttpAdapter.from_manifest(Ping, manifest)
    cors = adapter._config.spec.interfaces.http.cors
    assert cors is not None
    assert cors.origins == ["https://example.com"]


def test_from_manifest_disabled_raises(tmp_path: Path) -> None:
    manifest = _write_manifest(
        tmp_path,
        """
        spec:
          interfaces:
            http:
              enabled: false
        """,
    )
    with pytest.raises(ValueError, match="disabled"):
        HttpAdapter.from_manifest(Ping, manifest)


def test_manifest_config_from_dict() -> None:
    cfg = ManifestConfig.model_validate(
        {"metadata": {"version": "3.0"}, "spec": {"interfaces": {"http": {"port": 3000}}}}
    )
    assert cfg.spec.interfaces.http.port == 3000
    assert cfg.metadata.version == "3.0"
