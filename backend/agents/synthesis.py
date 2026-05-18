"""Synthesis agent that writes a cited research report."""

import time

from pydantic import BaseModel, Field

from backend.agents.base import BaseAgent
from backend.graph.state import ResearchState
from backend.models.schemas import AgentStatus


class SynthesisOutput(BaseModel):
    title: str
    markdown: str = Field(description="Complete professional markdown report with inline citations.")


class SynthesisAgent(BaseAgent):
    node_name = "synthesis"

    async def run(self, state: ResearchState) -> dict:
        started = time.perf_counter()
        source_context = "\n\n".join(
            f"[{idx}] {source.title}\nURL: {source.url}\nSnippet: {source.snippet}\nRaw: {(source.raw_content or '')[:1500]}"
            for idx, source in enumerate(state.search_results, start=1)
        )
        plan = state.planner_output.model_dump_json(indent=2) if state.planner_output else "{}"
        critique_context = ""
        if state.critique and not state.critique.passed:
            critique_context = f"""
Previous critique:
Unsupported claims: {state.critique.unsupported_claims}
Corrections: {state.critique.corrections}
Citation issues: {state.critique.citation_issues}

Revise the report to address these issues. Remove unsupported claims instead of overclaiming.
"""
        system = """
You are a principal research analyst. Write a polished, web-grounded report in Markdown.
Every factual claim that depends on web evidence must include inline citations like [1], [2].
Do not invent citations. Use only source numbers supplied in the context.
Include these sections: Title, Executive Summary, Introduction, Key Findings, Detailed Analysis,
Insights, Risks / Challenges, Conclusion, References.
"""
        user = f"""
User query:
{state.query}

Research plan:
{plan}

Sources:
{source_context}

{critique_context}

Write a clear, recruiter-impressive research report. References must list source title and URL.
"""
        try:
            output, usage = await self.structured_call(SynthesisOutput, system, user)
            retry_count = state.retry_count + 1 if state.critique and not state.critique.passed else state.retry_count
            return {
                "report_title": output.title,
                "report_markdown": output.markdown,
                "retry_count": retry_count,
                "token_usage": usage,
                "logs": state.logs
                + [
                    self.log(
                        self.node_name,
                        AgentStatus.completed,
                        "Draft report synthesized",
                        started,
                        characters=len(output.markdown),
                    )
                ],
            }
        except Exception as exc:
            self.logger.exception("synthesis_failed")
            fallback = self._fallback_report(state)
            return {
                "report_title": f"Research Report: {state.query}",
                "report_markdown": fallback,
                "errors": state.errors + [f"Synthesis failed: {exc}"],
                "logs": state.logs
                + [
                    self.log(
                        self.node_name,
                        AgentStatus.failed,
                        "Synthesis failed; generated evidence table fallback",
                        started,
                        error=str(exc),
                    )
                ],
            }

    @staticmethod
    def _fallback_report(state: ResearchState) -> str:
        lines = [
            f"# Research Report: {state.query}",
            "",
            "## Executive Summary",
            "The model synthesis step failed, so this fallback report preserves gathered evidence for review.",
            "",
            "## Key Findings",
        ]
        for index, source in enumerate(state.search_results, start=1):
            lines.append(f"- {source.title}: {source.snippet} [{index}]")
        lines.extend(["", "## References"])
        for index, source in enumerate(state.search_results, start=1):
            lines.append(f"[{index}] {source.title}. {source.url}")
        return "\n".join(lines)
