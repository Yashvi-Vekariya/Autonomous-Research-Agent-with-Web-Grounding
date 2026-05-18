"""Shared agent helpers."""

import json
import time
from typing import Any, TypeVar

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from backend.core.config import get_settings
from backend.core.logger import get_logger
from backend.models.schemas import AgentLog, AgentStatus, TokenUsage

ModelT = TypeVar("ModelT", bound=BaseModel)


class BaseAgent:
    """Base class with model construction and structured-output helpers."""

    node_name: str = "agent"

    def __init__(self) -> None:
        self.settings = get_settings()
        self.logger = get_logger(f"agent.{self.node_name}")
        self.llm = ChatOpenAI(
            model=self.settings.openai_model,
            api_key=self.settings.openai_api_key,
            temperature=0.2,
            timeout=self.settings.request_timeout_seconds,
            max_retries=self.settings.max_retries,
        )

    async def structured_call(
        self,
        schema: type[ModelT],
        system_prompt: str,
        user_prompt: str,
    ) -> tuple[ModelT, TokenUsage]:
        """Call GPT-4o with a Pydantic structured response schema."""

        model = self.llm.with_structured_output(schema)
        response = await model.ainvoke(
            [
                ("system", system_prompt),
                ("human", user_prompt),
            ]
        )
        usage = TokenUsage()
        metadata = getattr(response, "response_metadata", None)
        if isinstance(metadata, dict):
            token_data = metadata.get("token_usage") or {}
            usage = TokenUsage(
                prompt_tokens=token_data.get("prompt_tokens", 0),
                completion_tokens=token_data.get("completion_tokens", 0),
                total_tokens=token_data.get("total_tokens", 0),
            )
        return response, usage

    @staticmethod
    def log(
        node: str,
        status: AgentStatus,
        message: str,
        started_at: float | None = None,
        **metadata: Any,
    ) -> AgentLog:
        elapsed_ms = None if started_at is None else (time.perf_counter() - started_at) * 1000
        return AgentLog(
            node=node,
            status=status,
            message=message,
            elapsed_ms=elapsed_ms,
            metadata=json.loads(json.dumps(metadata, default=str)),
        )

