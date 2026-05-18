"""LangGraph orchestration for the autonomous research agent."""

import time

from langgraph.graph import END, START, StateGraph

from backend.agents.critique import CritiqueAgent
from backend.agents.planner import PlannerAgent
from backend.agents.search import SearchAgent
from backend.agents.synthesis import SynthesisAgent
from backend.graph.state import ResearchState
from backend.models.schemas import AgentStatus


async def planner_node(state: ResearchState) -> dict:
    return await PlannerAgent().run(ResearchState.model_validate(state))


async def search_node(state: ResearchState) -> dict:
    return await SearchAgent().run(ResearchState.model_validate(state))


async def synthesis_node(state: ResearchState) -> dict:
    return await SynthesisAgent().run(ResearchState.model_validate(state))


async def critique_node(state: ResearchState) -> dict:
    return await CritiqueAgent().run(ResearchState.model_validate(state))


async def finalize_node(state: ResearchState) -> dict:
    model_state = ResearchState.model_validate(state)
    started = time.perf_counter()
    log = {
        "logs": model_state.logs
        + [
            {
                "node": "finalize",
                "status": AgentStatus.completed.value,
                "message": "Final report package prepared",
                "elapsed_ms": (time.perf_counter() - started) * 1000,
                "metadata": {
                    "sources": len(model_state.search_results),
                    "critique_passed": bool(model_state.critique and model_state.critique.passed),
                },
            }
        ]
    }
    return log


def should_retry_search(state: ResearchState) -> str:
    model_state = ResearchState.model_validate(state)
    if model_state.search_results:
        return "synthesis"
    if model_state.retry_count < model_state.max_retries:
        return "search"
    return "synthesis"


def should_revise_report(state: ResearchState) -> str:
    model_state = ResearchState.model_validate(state)
    if model_state.critique and model_state.critique.passed:
        return "finalize"
    if model_state.retry_count < model_state.max_retries:
        return "synthesis"
    return "finalize"


def build_research_graph():
    """Build the START -> planner -> search -> synthesis -> critique -> finalize -> END graph."""

    graph = StateGraph(ResearchState)
    graph.add_node("planner", planner_node)
    graph.add_node("search", search_node)
    graph.add_node("synthesis", synthesis_node)
    graph.add_node("critique", critique_node)
    graph.add_node("finalize", finalize_node)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "search")
    graph.add_conditional_edges("search", should_retry_search, {"search": "search", "synthesis": "synthesis"})
    graph.add_edge("synthesis", "critique")
    graph.add_conditional_edges(
        "critique",
        should_revise_report,
        {"synthesis": "synthesis", "finalize": "finalize"},
    )
    graph.add_edge("finalize", END)
    return graph.compile()
