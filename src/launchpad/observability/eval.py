from __future__ import annotations

import abc
from dataclasses import dataclass

from pydantic import BaseModel


@dataclass
class EvalContext:
    capability: str
    version: str
    input: BaseModel
    output: BaseModel
    duration_ms: float


class EvalHook(abc.ABC):
    """Base class for eval hooks.

    Subclass and implement `on_run` to receive every successful capability
    result — pipe to an evaluation pipeline, assertion checks, a dataset
    logger, or an LLM-as-judge scorer.
    """

    @abc.abstractmethod
    def on_run(self, ctx: EvalContext) -> None: ...

    async def aon_run(self, ctx: EvalContext) -> None:
        self.on_run(ctx)
