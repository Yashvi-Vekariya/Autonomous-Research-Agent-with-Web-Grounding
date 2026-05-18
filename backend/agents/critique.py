"""Critique agent that checks factual support and citation quality."""

import time

from backend.agents.base import BaseAgent
from backend.agents.critique_checks import local_citation_checks
from backend.graph.state import ResearchState
from backend.models.schemas import AgentStatus, CritiqueResult


class CritiqueAgent(BaseAgent):
    node_name = "critique"

    async def run(self, state: ResearchState) -> dict:
        started = time.perf_counter()
        source_context = "\n".join(
            f"[{idx}] {source.title} | {source.url} | {source.snippet}"
            for idx, source in enumerate(state.search_results, start=1)
        )
        system = """
You are a skeptical fact-checking agent. Validate the report against the source list.
Flag claims that lack citations, citations that do not match source evidence, and broad claims that overreach.
Return a confidence score from 0 to 1 and whether the report passes.
"""
        user = f"""
Report:
{state.report_markdown}

Allowed sources:
{source_context}
"""
        try:
            critique, usage = await self.structured_call(CritiqueResult, system, user)
            citation_issues = local_citation_checks(state.report_markdown, len(state.search_results))
            critique.citation_issues = sorted(set(critique.citation_issues + citation_issues))
            critique.passed = critique.confidence_score >= 0.72 and not critique.unsupported_claims
            return {
                "critique": critique,
                "token_usage": usage,
                "logs": state.logs
                + [
                    self.log(
                        self.node_name,
                        AgentStatus.completed,
                        "Report critique completed",
                        started,
                        confidence=critique.confidence_score,
                        unsupported_claims=len(critique.unsupported_claims),
                    )
                ],
            }
        except Exception as exc:
            self.logger.exception("critique_failed")
            fallback = CritiqueResult(
                confidence_score=0.55,
                unsupported_claims=["Automated critique failed; human review recommended."],
                corrections=[str(exc)],
                citation_issues=local_citation_checks(
                    state.report_markdown,
                    len(state.search_results),
                ),
                passed=False,
            )
            return {
                "critique": fallback,
                "errors": state.errors + [f"Critique failed: {exc}"],
                "logs": state.logs
                + [
                    self.log(
                        self.node_name,
                        AgentStatus.failed,
                        "Critique failed; local citation checks used",
                        started,
                        error=str(exc),
                    )
                ],
            }
