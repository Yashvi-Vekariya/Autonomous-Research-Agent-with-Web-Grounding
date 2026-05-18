import pytest

from backend.models.schemas import CritiqueResult, ResearchReport

pytest.importorskip("reportlab")

from backend.services.pdf_service import PDFService


def test_pdf_service_renders_file(tmp_path):
    report = ResearchReport(
        query="test query",
        title="Test Report",
        markdown="# Test Report\n\n## Executive Summary\nEvidence [1]\n\n## References\n[1] Source",
        critique=CritiqueResult(confidence_score=0.9, passed=True),
    )
    path = PDFService(output_dir=str(tmp_path)).render(report)
    assert path.endswith(".pdf")
    assert (tmp_path / f"{report.id}.pdf").exists()
