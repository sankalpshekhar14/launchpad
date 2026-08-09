import pytest
from pydantic import BaseModel

from launchpad import Capability, EvalContext, EvalHook, capability


class HookInput(BaseModel):
    value: int


class HookOutput(BaseModel):
    result: int


class CollectingHook(EvalHook):
    def __init__(self) -> None:
        self.calls: list[EvalContext] = []

    def on_run(self, ctx: EvalContext) -> None:
        self.calls.append(ctx)


@capability(name="hook-test", version="2.0")
class HookTestCap(Capability[HookInput, HookOutput]):
    def run(self, input: HookInput) -> HookOutput:
        return HookOutput(result=input.value * 2)


@pytest.fixture(autouse=True)
def clear_hooks():
    HookTestCap.eval_hooks = []
    yield
    HookTestCap.eval_hooks = []


async def test_hook_receives_context():
    hook = CollectingHook()
    HookTestCap.eval_hooks.append(hook)

    await HookTestCap().arun(HookInput(value=5))

    assert len(hook.calls) == 1
    ctx = hook.calls[0]
    assert ctx.capability == "hook-test"
    assert ctx.version == "2.0"
    assert ctx.input == HookInput(value=5)
    assert ctx.output == HookOutput(result=10)
    assert ctx.duration_ms >= 0


async def test_multiple_hooks_all_called():
    h1, h2 = CollectingHook(), CollectingHook()
    HookTestCap.eval_hooks.extend([h1, h2])

    await HookTestCap().arun(HookInput(value=3))

    assert len(h1.calls) == 1
    assert len(h2.calls) == 1


async def test_hook_not_called_on_error():
    @capability(name="hook-error-test", version="1.0")
    class ErrorCap(Capability[HookInput, HookOutput]):
        eval_hooks: list = []

        def run(self, input: HookInput) -> HookOutput:
            raise RuntimeError("boom")

    hook = CollectingHook()
    ErrorCap.eval_hooks.append(hook)

    with pytest.raises(RuntimeError):
        await ErrorCap().arun(HookInput(value=1))

    assert len(hook.calls) == 0


async def test_async_hook_override():
    results: list[str] = []

    class AsyncHook(EvalHook):
        def on_run(self, ctx: EvalContext) -> None:
            results.append("sync")

        async def aon_run(self, ctx: EvalContext) -> None:
            results.append("async")

    HookTestCap.eval_hooks.append(AsyncHook())
    await HookTestCap().arun(HookInput(value=1))
    assert results == ["async"]
