"""Public API and internal workflow schemas."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, HttpUrl, field_validator


class ResearchDepth(str, Enum):
    quick = "quick"
    standard = "standard"
    deep = "deep"


class AgentStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class ResearchRequest(BaseModel):
    query: str = Field(..., min_length=5, max_length=500)
    depth: ResearchDepth = ResearchDepth.standard
    include_pdf: bool = True

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        return " ".join(value.strip().split())


class PlannerOutput(BaseModel):
    research_goal: str
    subtopics: list[str] = Field(default_factory=list)
    search_queries: list[str] = Field(default_factory=list)
    strategy: str = "balanced web-grounded research"


class Source(BaseModel):
    title: str
    url: HttpUrl
    snippet: str = ""
    raw_content: str | None = None
    score: float = 0.0
    credibility: float = 0.5
    query: str | None = None


class SearchResultBundle(BaseModel):
    query: str
    sources: list[Source] = Field(default_factory=list)
    error: str | None = None


class CritiqueResult(BaseModel):
    confidence_score: float = Field(ge=0.0, le=1.0)
    unsupported_claims: list[str] = Field(default_factory=list)
    corrections: list[str] = Field(default_factory=list)
    citation_issues: list[str] = Field(default_factory=list)
    passed: bool = False


class AgentLog(BaseModel):
    node: str
    status: AgentStatus
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    elapsed_ms: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ResearchReport(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    query: str
    title: str
    markdown: str
    references: list[Source] = Field(default_factory=list)
    critique: CritiqueResult
    pdf_path: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0.0
    token_usage: TokenUsage = Field(default_factory=TokenUsage)
    logs: list[AgentLog] = Field(default_factory=list)


class ResearchResponse(BaseModel):
    report_id: str
    status: AgentStatus
    report: ResearchReport | None = None
    message: str


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
