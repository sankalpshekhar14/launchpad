"""Minimal example: define and run a capability directly."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "src"))

from pydantic import BaseModel

from launchpad import Capability, capability


class EchoInput(BaseModel):
    text: str


class EchoOutput(BaseModel):
    text: str


@capability(name="echo", version="1.0", description="Returns the input text unchanged")
class Echo(Capability[EchoInput, EchoOutput]):
    def run(self, input: EchoInput) -> EchoOutput:
        return EchoOutput(text=input.text)


if __name__ == "__main__":
    cap = Echo()
    result = cap.run(EchoInput(text="Hello, Launchpad!"))
    print(result)
