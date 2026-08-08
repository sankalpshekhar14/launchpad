import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from launchpad import Capability, capability
from launchpad.adapters.http import HttpAdapter


class EchoInput(BaseModel):
    text: str
    shout: bool = False


class EchoOutput(BaseModel):
    text: str


@capability(name="echo-adapter-test", version="1.0")
class Echo(Capability[EchoInput, EchoOutput]):
    def run(self, input: EchoInput) -> EchoOutput:
        return EchoOutput(text=input.text.upper() if input.shout else input.text)


@pytest.fixture()
def client() -> TestClient:
    return TestClient(HttpAdapter(Echo).app)


def test_health(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["capability"] == "echo-adapter-test"


def test_run_basic(client: TestClient) -> None:
    resp = client.post("/echo-adapter-test", json={"text": "hello"})
    assert resp.status_code == 200
    assert resp.json()["text"] == "hello"


def test_run_with_optional_param(client: TestClient) -> None:
    resp = client.post("/echo-adapter-test", json={"text": "hello", "shout": True})
    assert resp.status_code == 200
    assert resp.json()["text"] == "HELLO"


def test_run_missing_required_field(client: TestClient) -> None:
    resp = client.post("/echo-adapter-test", json={})
    assert resp.status_code == 422


def test_openapi_schema_exists(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    assert "echo-adapter-test" in resp.json()["info"]["title"]
