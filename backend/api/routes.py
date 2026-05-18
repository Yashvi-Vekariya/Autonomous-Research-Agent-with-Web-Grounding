"""HTTP and WebSocket API routes."""

import asyncio

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

from backend.core.config import get_settings
from backend.models.schemas import AgentStatus, HealthResponse, ResearchRequest, ResearchResponse

router = APIRouter()


def get_report_service():
    """Import the heavy graph service lazily so health checks stay lightweight."""

    from backend.services.report_service import ReportService

    return ReportService()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(status="ok", app=settings.app_name, environment=settings.environment)


@router.post("/research", response_model=ResearchResponse, status_code=201)
async def research(request: ResearchRequest) -> ResearchResponse:
    try:
        report = await get_report_service().run_research(request)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Research failed: {exc}") from exc
    return ResearchResponse(
        report_id=report.id,
        status=AgentStatus.completed,
        report=report,
        message="Research completed successfully.",
    )


@router.get("/report/{report_id}")
async def get_report(report_id: str) -> ResearchResponse:
    report = get_report_service().get_report(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return ResearchResponse(
        report_id=report.id,
        status=AgentStatus.completed,
        report=report,
        message="Report loaded.",
    )


@router.get("/report/{report_id}/pdf")
async def get_report_pdf(report_id: str) -> FileResponse:
    report = get_report_service().get_report(report_id)
    if report is None or not report.pdf_path:
        raise HTTPException(status_code=404, detail="PDF not found.")
    return FileResponse(report.pdf_path, media_type="application/pdf", filename=f"{report_id}.pdf")


@router.websocket("/ws/research")
async def research_websocket(websocket: WebSocket) -> None:
    """Simple WebSocket progress endpoint for Streamlit or custom clients."""

    await websocket.accept()
    try:
        payload = await websocket.receive_json()
        request = ResearchRequest.model_validate(payload)
        await websocket.send_json({"node": "api", "status": "running", "message": "Research started"})
        task = asyncio.create_task(get_report_service().run_research(request))
        while not task.done():
            await websocket.send_json({"node": "workflow", "status": "running", "message": "Agents are working"})
            await asyncio.sleep(2)
        report = task.result()
        await websocket.send_json({"node": "workflow", "status": "completed", "report_id": report.id})
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await websocket.send_json({"node": "workflow", "status": "failed", "message": str(exc)})
    finally:
        await websocket.close()
