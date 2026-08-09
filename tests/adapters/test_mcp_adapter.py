import textwrap
from pathlib import Path

import pytest
from pydantic import BaseModel

from launchpad import Capability, capability
from launchpad.adapters.mcp import McpAdapter
from launchpad.config import ManifestConfig


class SumInput(BaseModel):
    a: int
    b: int


class SumOutput(BaseModel):
    result: int


@capability(name="add", version="1.0", description="Adds two numbers.")
class Add(Capability[SumInput, SumOutput]):
    def run(self, input: SumInput) -> SumOutput:
        return SumOutput(result=input.a + input.b)


def _manifest(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "launchpad.yml"
    p.write_text(textwrap.dedent(content))
    return p


@pytest.fixture()
def adapter() -> McpAdapter:
    cfg = ManifestConfig.model_validate(
        {"spec": {"interfaces": {"mcp": {"enabled": True}}}}
    )
    return McpAdapter(Add, cfg)


def test_server_is_built(adapter: McpAdapter) -> None:
    assert adapter.server is not None
    assert adapter.server.name == "add"


async def test_tool_registered(adapter: McpAdapter) -> None:
    tools = await adapter.server.list_tools()
    assert len(tools) == 1
    assert tools[0].name == "add"
    assert tools[0].description == "Adds two numbers."


async def test_tool_call(adapter: McpAdapter) -> None:
    _content, structured = await adapter.server.call_tool("add", {"input": {"a": 3, "b": 4}})
    assert structured["result"] == 7


def test_disabled_raises() -> None:
    cfg = ManifestConfig.model_validate(
        {"spec": {"interfaces": {"mcp": {"enabled": False}}}}
    )
    with pytest.raises(ValueError, match="disabled"):
        McpAdapter(Add, cfg)


def test_from_manifest(tmp_path: Path) -> None:
    p = _manifest(
        tmp_path,
        """
        spec:
          interfaces:
            mcp:
              enabled: true
              transport: stdio
        """,
    )
    adapter = McpAdapter.from_manifest(Add, p)
    assert adapter._mcp.transport == "stdio"


def test_from_manifest_sse(tmp_path: Path) -> None:
    p = _manifest(
        tmp_path,
        """
        spec:
          interfaces:
            mcp:
              enabled: true
              transport: sse
              host: 127.0.0.1
              port: 9000
        """,
    )
    adapter = McpAdapter.from_manifest(Add, p)
    assert adapter._mcp.transport == "sse"
    assert adapter._mcp.port == 9000


def test_mcp_disabled_by_default() -> None:
    cfg = ManifestConfig()
    assert cfg.spec.interfaces.mcp.enabled is False
