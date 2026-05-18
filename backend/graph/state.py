"""LangGraph state model for research workflow memory."""

from typing import Any

from pydantic import BaseModel, Field

from backend.models.schemas import (
    AgentLog,
    CritiqueResult,
    PlannerOutput,
    ResearchDepth,
    Source,
    TokenUsage,
)


class ResearchState(BaseModel):
    """Persistent graph state passed between all agents."""

    report_id: str
    query: str
    depth: ResearchDepth = ResearchDepth.standard
    include_pdf: bool = True
    planner_output: PlannerOutput | None = None
    search_results: list[Source] = Field(default_factory=list)
    report_markdown: str = ""
    report_title: str = ""
    critique: CritiqueResult | None = None
    pdf_path: str | None = None
    logs: list[AgentLog] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 2
    token_usage: TokenUsage = Field(default_factory=TokenUsage)
    timings: dict[str, float] = Field(default_factory=dict)
    memory: dict[str, Any] = Field(default_factory=dict)

