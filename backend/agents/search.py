"""Search agent that gathers web-grounded evidence through Tavily."""

import time

from backend.agents.base import BaseAgent
from backend.graph.state import ResearchState
from backend.models.schemas import AgentStatus
from backend.tools.tavily_tool import TavilySearchTool


class SearchAgent(BaseAgent):
    node_name = "search"

    def __init__(self) -> None:
        super().__init__()
        self.tool = TavilySearchTool()

    async def run(self, state: ResearchState) -> dict:
        started = time.perf_counter()
        queries = [state.query]
        if state.planner_output:
            queries = state.planner_output.search_queries or queries

        try:
            sources = await self.tool.search_many(queries, state.depth)
            if not sources:
                return {
                    "errors": state.errors + ["Search returned no sources."],
                    "retry_count": state.retry_count + 1,
                    "logs": state.logs
                    + [
                        self.log(
                            self.node_name,
                            AgentStatus.failed,
                            "No web sources were returned",
                            started,
                            queries=queries,
                        )
                    ],
                }
            return {
                "search_results": sources,
                "logs": state.logs
                + [
                    self.log(
                        self.node_name,
                        AgentStatus.completed,
                        "Web-grounded sources collected",
                        started,
                        queries=len(queries),
                        sources=len(sources),
                    )
                ],
                "memory": {
                    **state.memory,
                    "source_count": len(sources),
                    "top_domains": [source.url.host for source in sources[:5]],
                },
            }
        except Exception as exc:
            self.logger.exception("search_failed")
            return {
                "errors": state.errors + [f"Search failed: {exc}"],
                "retry_count": state.retry_count + 1,
                "logs": state.logs
                + [
                    self.log(
                        self.node_name,
                        AgentStatus.failed,
                        "Search failed",
                        started,
                        error=str(exc),
                    )
                ],
            }
