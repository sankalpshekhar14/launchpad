import abc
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

    @abc.abstractmethod
    def run(self, input: InputT) -> OutputT:  # noqa: A002
        ...

    async def arun(self, input: InputT) -> OutputT:  # noqa: A002
        return self.run(input)

    @classmethod
    def input_type(cls) -> type[BaseModel]:
        """Return the concrete InputT for this capability class."""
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
        """Return the concrete OutputT for this capability class."""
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
