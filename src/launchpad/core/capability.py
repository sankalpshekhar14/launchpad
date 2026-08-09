from __future__ import annotations

import abc
import time
from typing import Any, ClassVar, Generic, TypeVar, get_args

from pydantic import BaseModel

InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT", bound=BaseModel)


class CapabilityMeta(BaseModel):
    name: str
    version: str = "1.0"
    description: str = ""


class Capability(abc.ABC, Generic[InputT, OutputT]):
    meta: ClassVar[CapabilityMeta]

    # Set to False to suppress input/output payload logging (e.g. sensitive data).
    log_io: ClassVar[bool] = True

    # Register EvalHook instances here to receive every successful result.
    eval_hooks: ClassVar[list[Any]] = []

    @abc.abstractmethod
    def run(self, input: InputT) -> OutputT:  # noqa: A002
        ...

    async def arun(self, input: InputT) -> OutputT:  # noqa: A002
        from launchpad.observability.logging import get_capability_logger

        logger = get_capability_logger(self.meta.name)
        log_io = self.__class__.log_io

        extra: dict[str, Any] = {
            "capability": self.meta.name,
            "capability_version": self.meta.version,
        }
        if log_io:
            extra["input"] = input.model_dump()

        logger.info("capability.run.start", extra=extra)
        start = time.perf_counter()

        try:
            output = self.run(input)
        except Exception as exc:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.error(
                "capability.run.error",
                extra={
                    **extra,
                    "duration_ms": round(duration_ms, 3),
                    "error": str(exc),
                    "error_type": type(exc).__name__,
                },
                exc_info=True,
            )
            raise

        duration_ms = (time.perf_counter() - start) * 1000
        success_extra = {**extra, "duration_ms": round(duration_ms, 3)}
        if log_io:
            success_extra["output"] = output.model_dump()
        logger.info("capability.run.success", extra=success_extra)

        for hook in self.__class__.eval_hooks:
            from launchpad.observability.eval import EvalContext
            ctx = EvalContext(
                capability=self.meta.name,
                version=self.meta.version,
                input=input,
                output=output,
                duration_ms=duration_ms,
            )
            await hook.aon_run(ctx)

        return output

    @classmethod
    def input_type(cls) -> type[BaseModel]:
        for base in getattr(cls, "__orig_bases__", []):
            args = get_args(base)
            if args and isinstance(args[0], type) and issubclass(args[0], BaseModel):
                return args[0]
        raise TypeError(
            f"{cls.__name__} must subclass Capability[InputModel, OutputModel] "
            "with concrete Pydantic models."
        )

    @classmethod
    def output_type(cls) -> type[BaseModel]:
        for base in getattr(cls, "__orig_bases__", []):
            args = get_args(base)
            if len(args) >= 2 and isinstance(args[1], type) and issubclass(args[1], BaseModel):
                return args[1]
        raise TypeError(
            f"{cls.__name__} must subclass Capability[InputModel, OutputModel] "
            "with concrete Pydantic models."
        )


def capability(name: str, version: str = "1.0", description: str = "") -> Any:
    """Class decorator that attaches metadata to a Capability."""

    def decorator(cls: type[Capability]) -> type[Capability]:  # type: ignore[type-arg]
        cls.meta = CapabilityMeta(name=name, version=version, description=description)
        return cls

    return decorator
