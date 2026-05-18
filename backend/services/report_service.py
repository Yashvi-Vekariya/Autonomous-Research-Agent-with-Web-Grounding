"""High-level orchestration service for research requests."""

import time
from uuid import uuid4

from backend.graph.state import ResearchState
from backend.graph.workflow import build_research_graph
from backend.models.schemas import AgentLog, AgentStatus, ResearchReport, ResearchRequest
from backend.services.pdf_service import PDFService
from backend.storage.repository import ReportRepository


class ReportService:
    """Execute LangGraph workflows and persist completed reports."""

    def __init__(self) -> None:
        self.repository = ReportRepository()
        self.pdf_service = PDFService()
        self.graph = build_research_graph()

    async def run_research(self, request: ResearchRequest) -> ResearchReport:
        started = time.perf_counter()
        report_id = str(uuid4())
        initial = ResearchState(
            report_id=report_id,
            query=request.query,
            depth=request.depth,
            include_pdf=request.include_pdf,
        )
        result = await self.graph.ainvoke(initial)
        state = ResearchState.model_validate(result)
        duration_ms = (time.perf_counter() - started) * 1000

        if state.critique is None:
            raise RuntimeError("Research workflow finished without critique results.")

        report = ResearchReport(
            id=report_id,
            query=request.query,
            title=state.report_title or f"Research Report: {request.query}",
            markdown=state.report_markdown,
            references=state.search_results,
            critique=state.critique,
            pdf_path=state.pdf_path,
            duration_ms=duration_ms,
            token_usage=state.token_usage,
            logs=state.logs
            + [
                AgentLog(
                    node="service",
                    status=AgentStatus.completed,
                    message="Research workflow completed",
                    elapsed_ms=duration_ms,
                )
            ],
        )

        if request.include_pdf:
            report.pdf_path = self.pdf_service.render(report)

        self.repository.save(report)
        return report

    def get_report(self, report_id: str) -> ResearchReport | None:
        return self.repository.get(report_id)

