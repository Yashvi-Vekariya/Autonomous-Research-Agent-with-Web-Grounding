"""Async Tavily search adapter with source ranking and deduplication."""

import asyncio
from urllib.parse import urlparse

from tavily import AsyncTavilyClient

from backend.core.config import get_settings
from backend.core.logger import get_logger
from backend.models.schemas import ResearchDepth, SearchResultBundle, Source

logger = get_logger("tool.tavily")


TRUSTED_DOMAINS = {
    "edu": 0.15,
    "gov": 0.18,
    "org": 0.08,
}


def score_source(url: str, tavily_score: float) -> float:
    """Blend Tavily relevance with a small domain credibility prior."""

    parsed = urlparse(url)
    suffix = parsed.netloc.split(".")[-1].lower()
    credibility_boost = TRUSTED_DOMAINS.get(suffix, 0.0)
    return min(1.0, max(0.0, tavily_score + credibility_boost))


class TavilySearchTool:
    """Production wrapper around Tavily's async search client."""

    def __init__(self) -> None:
        settings = get_settings()
        self.client = AsyncTavilyClient(api_key=settings.tavily_api_key)

    async def search_one(
        self,
        query: str,
        depth: ResearchDepth,
        max_results: int,
    ) -> SearchResultBundle:
        """Search Tavily once and normalize results."""

        search_depth = "advanced" if depth == ResearchDepth.deep else "basic"
        try:
            response = await self.client.search(
                query=query,
                search_depth=search_depth,
                max_results=max_results,
                include_answer=False,
                include_raw_content=depth != ResearchDepth.quick,
            )
        except Exception as exc:
            logger.exception("tavily_search_failed query=%s", query)
            return SearchResultBundle(query=query, error=str(exc))

        sources: list[Source] = []
        for item in response.get("results", []):
            url = item.get("url")
            if not url:
                continue
            tavily_score = float(item.get("score") or 0)
            blended_score = score_source(url, tavily_score)
            sources.append(
                Source(
                    title=item.get("title") or "Untitled source",
                    url=url,
                    snippet=item.get("content") or "",
                    raw_content=item.get("raw_content"),
                    score=blended_score,
                    credibility=blended_score,
                    query=query,
                )
            )
        return SearchResultBundle(query=query, sources=sources)

    async def search_many(
        self,
        queries: list[str],
        depth: ResearchDepth,
    ) -> list[Source]:
        """Run searches concurrently and return ranked, deduplicated sources."""

        per_query = {ResearchDepth.quick: 4, ResearchDepth.standard: 5, ResearchDepth.deep: 7}[depth]
        bundles = await asyncio.gather(
            *(self.search_one(query, depth, per_query) for query in queries),
            return_exceptions=False,
        )
        by_url: dict[str, Source] = {}
        for bundle in bundles:
            for source in bundle.sources:
                key = str(source.url).rstrip("/")
                existing = by_url.get(key)
                if existing is None or source.score > existing.score:
                    by_url[key] = source

        ranked = sorted(by_url.values(), key=lambda item: item.score, reverse=True)
        source_limit = {ResearchDepth.quick: 8, ResearchDepth.standard: 14, ResearchDepth.deep: 24}[depth]
        return ranked[:source_limit]

