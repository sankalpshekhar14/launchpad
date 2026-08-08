from pydantic import BaseModel

from launchpad import Capability, capability


class EchoInput(BaseModel):
    text: str


class EchoOutput(BaseModel):
    text: str


@capability(name="echo-test", version="1.0")
class Echo(Capability[EchoInput, EchoOutput]):
    def run(self, input: EchoInput) -> EchoOutput:
        return EchoOutput(text=input.text)


def test_echo_happy_path() -> None:
    result = Echo().run(EchoInput(text="hello"))
    assert result.text == "hello"


def test_echo_empty_string() -> None:
    result = Echo().run(EchoInput(text=""))
    assert result.text == ""


def test_input_type_resolved() -> None:
    assert Echo.input_type() is EchoInput


def test_output_type_resolved() -> None:
    assert Echo.output_type() is EchoOutput
