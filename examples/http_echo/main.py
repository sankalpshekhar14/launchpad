"""HTTP adapter example: expose a capability as a FastAPI service.

Run:
    python examples/http_echo/main.py

Then test:
    curl http://localhost:8080/health
    curl -X POST http://localhost:8080/echo-http \
        -H "Content-Type: application/json" \
        -d '{"text": "hello", "shout": false}'
    # OpenAPI docs at http://localhost:8080/docs
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "src"))

from pydantic import BaseModel

from launchpad import Capability, capability
from launchpad.adapters.http import HttpAdapter


class EchoInput(BaseModel):
    text: str
    shout: bool = False


class EchoOutput(BaseModel):
    text: str


@capability(name="echo-http", version="1.0", description="Returns the input text unchanged")
class Echo(Capability[EchoInput, EchoOutput]):
    def run(self, input: EchoInput) -> EchoOutput:
        return EchoOutput(text=input.text.upper() if input.shout else input.text)


if __name__ == "__main__":
    HttpAdapter(Echo).serve(port=8080)
