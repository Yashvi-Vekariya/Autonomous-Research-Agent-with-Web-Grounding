"""Planner agent that turns a user question into a research strategy."""

import time
from uuid import uuid4

from backend.agents.base import BaseAgent
from backend.graph.state import ResearchState
from backend.models.schemas import AgentStatus, PlannerOutput, ResearchDepth


class PlannerAgent(BaseAgent):
    node_name = "planner"

    async def run(self, state: ResearchState) -> dict:
        started = time.perf_counter()
        depth_counts = {
            ResearchDepth.quick: 3,
            ResearchDepth.standard: 5,
            ResearchDepth.deep: 8,
        }
        query_count = depth_counts[state.depth]

        system = """
You are a senior research planning agent. Create precise web-searchable research plans.
Return only fields requested by the schema. Queries must be diverse, specific, and citation friendly.
"""
        user = f"""
Research topic: {state.query}
Depth: {state.depth.value}
Create {query_count} high-quality search queries and a concise plan.
"""
        try:
            output, usage = await self.structured_call(PlannerOutput, system, user)
            if not output.search_queries:
                output.search_queries = [state.query]
            output.search_queries = output.search_queries[:query_count]
            return {
                "planner_output": output,
                "token_usage": usage,
                "logs": state.logs
                + [
                    self.log(
                        self.node_name,
                        AgentStatus.completed,
                        "Research plan created",
                        started,
                        subtopics=len(output.subtopics),
                        search_queries=len(output.search_queries),
                    )
                ],
                "memory": {
                    **state.memory,
                    "plan_id": str(uuid4()),
                    "research_goal": output.research_goal,
                },
            }
        except Exception as exc:
            self.logger.exception("planner_failed")
            fallback = PlannerOutput(
                research_goal=f"Answer the research question: {state.query}",
                subtopics=[state.query],
                search_queries=[state.query],
                strategy="fallback direct search because planning failed",
            )
            return {
                "planner_output": fallback,
                "errors": state.errors + [f"Planner failed: {exc}"],
                "logs": state.logs
                + [
                    self.log(
                        self.node_name,
                        AgentStatus.failed,
                        "Planner failed; using direct-query fallback",
                        started,
                        error=str(exc),
                    )
                ],
            }

