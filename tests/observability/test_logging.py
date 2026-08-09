import json
import logging
from typing import Generator

import pytest
from pydantic import BaseModel

from launchpad import Capability, capability
from launchpad.observability.logging import JsonFormatter


class MsgInput(BaseModel):
    text: str


class MsgOutput(BaseModel):
    text: str


@capability(name="log-test", version="1.0")
class LogTestCap(Capability[MsgInput, MsgOutput]):
    def run(self, input: MsgInput) -> MsgOutput:
        return MsgOutput(text=input.text)


@capability(name="log-test-no-io", version="1.0")
class LogTestNoIO(Capability[MsgInput, MsgOutput]):
    log_io = False

    def run(self, input: MsgInput) -> MsgOutput:
        return MsgOutput(text=input.text)


@capability(name="log-test-error", version="1.0")
class LogTestError(Capability[MsgInput, MsgOutput]):
    def run(self, input: MsgInput) -> MsgOutput:
        raise ValueError("something went wrong")


class RecordingHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


@pytest.fixture()
def handler() -> Generator[RecordingHandler, None, None]:
    h = RecordingHandler()
    root = logging.getLogger("launchpad.capability")
    root.addHandler(h)
    root.setLevel(logging.DEBUG)
    yield h
    root.removeHandler(h)


def _find(records: list[logging.LogRecord], message: str) -> logging.LogRecord | None:
    for r in records:
        if r.message == message:
            return r
    return None


async def test_logs_start_and_success(handler: RecordingHandler) -> None:
    await LogTestCap().arun(MsgInput(text="hello"))
    messages = [r.getMessage() for r in handler.records]
    assert "capability.run.start" in messages
    assert "capability.run.success" in messages


async def test_logs_input_output(handler: RecordingHandler) -> None:
    await LogTestCap().arun(MsgInput(text="hello"))
    success = _find(handler.records, "capability.run.success")
    assert success is not None
    assert success.input == {"text": "hello"}  # type: ignore[attr-defined]
    assert success.output == {"text": "hello"}  # type: ignore[attr-defined]


async def test_log_io_false_omits_payloads(handler: RecordingHandler) -> None:
    await LogTestNoIO().arun(MsgInput(text="secret"))
    for r in handler.records:
        assert not hasattr(r, "input")
        assert not hasattr(r, "output")


async def test_logs_duration(handler: RecordingHandler) -> None:
    await LogTestCap().arun(MsgInput(text="hello"))
    success = _find(handler.records, "capability.run.success")
    assert success is not None
    assert hasattr(success, "duration_ms")
    assert success.duration_ms >= 0  # type: ignore[attr-defined]


async def test_logs_error(handler: RecordingHandler) -> None:
    with pytest.raises(ValueError):
        await LogTestError().arun(MsgInput(text="hello"))
    error = _find(handler.records, "capability.run.error")
    assert error is not None
    assert error.error_type == "ValueError"  # type: ignore[attr-defined]
    assert "something went wrong" in error.error  # type: ignore[attr-defined]


def test_json_formatter() -> None:
    formatter = JsonFormatter()
    logger = logging.getLogger("test.json")
    record = logger.makeRecord(
        "test.json", logging.INFO, "", 0, "capability.run.success", (), None,
    )
    record.__dict__.update({"capability": "echo", "duration_ms": 12.3})
    output = json.loads(formatter.format(record))
    assert output["level"] == "INFO"
    assert output["capability"] == "echo"
    assert output["duration_ms"] == 12.3
