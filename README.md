# Autonomous Research Agent with Web Grounding

Production-grade multi-agent AI research platform built with LangGraph, LangChain, GPT-4o, Tavily Search, FastAPI, Streamlit, Pydantic, async Python, and Docker.

This project is designed as a portfolio-quality Agentic AI system: a user submits a research question, planner/search/synthesis/critique agents collaborate through a LangGraph workflow, Tavily grounds the answer in live web sources, GPT-4o writes a cited report, a critique agent checks support and citation quality, and the platform exports Markdown plus a styled PDF.

## Features

- Multi-agent orchestration with LangGraph
- Planner, Search, Synthesis, Critique, and Finalize nodes
- GPT-4o structured outputs via LangChain
- Tavily web-grounded search with async execution
- Citation tracking, source ranking, and deduplication
- Hallucination and unsupported-claim critique loop
- Research depth modes: quick, standard, deep
- FastAPI backend with `/research`, `/health`, `/report/{id}`, PDF download, and WebSocket progress endpoint
- Streamlit frontend with live workflow indicators, logs, sources, report viewer, and export controls
- PDF generation with cover page, table of contents, headings, citations, and page footer
- SQLite report persistence and optional Redis cache hook
- Structured logging, retry policies, error handling, and timing metrics
- Docker and Docker Compose deployment
- Tests, Ruff, Black, mypy, pre-commit, and GitHub Actions CI

## Architecture

```mermaid
flowchart LR
    U["User / Streamlit UI"] --> API["FastAPI Backend"]
    API --> G["LangGraph Workflow"]
    G --> P["Planner Agent"]
    P --> S["Search Agent"]
    S --> T["Tavily Search API"]
    S --> Y["Synthesis Agent"]
    Y --> C["Critique Agent"]
    C --> F["Final Report Generator"]
    F --> PDF["PDF Service"]
    F --> DB["SQLite Reports"]
    API --> U
```

## LangGraph Workflow

```mermaid
sequenceDiagram
    participant User
    participant API as FastAPI
    participant Graph as LangGraph
    participant Planner
    participant Search
    participant Tavily
    participant Synthesis
    participant Critique
    participant PDF

    User->>API: POST /research
    API->>Graph: Initialize ResearchState
    Graph->>Planner: create plan and search queries
    Planner->>Search: subtopics and priorities
    Search->>Tavily: async web searches
    Tavily-->>Search: sources and snippets
    Search->>Synthesis: ranked evidence
    Synthesis->>Critique: cited report draft
    Critique-->>Synthesis: corrections if confidence is low
    Critique->>PDF: final report
    PDF-->>API: PDF path
    API-->>User: report, sources, logs, PDF link
```

## Folder Structure

```text
backend/
  agents/
    planner.py
    search.py
    synthesis.py
    critique.py
  graph/
    workflow.py
    state.py
  tools/
    tavily_tool.py
  services/
    pdf_service.py
    report_service.py
  storage/
    cache.py
    repository.py
  api/
    routes.py
  core/
    config.py
    logger.py
    retry.py
  models/
    schemas.py
  main.py
frontend/
  streamlit_app.py
tests/
.github/workflows/ci.yml
Dockerfile
docker-compose.yml
requirements.txt
pyproject.toml
.env.example
```

## Agent State

`ResearchState` is the memory object passed through the graph. It stores the original query, research depth, planner output, ranked sources, report markdown, critique results, PDF path, logs, retry counts, token usage, timings, and arbitrary memory fields for future expansion.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```


https://omni-mind-weave-96.lovable.app/

https://autonomous-research-agen-wwfzafl.gamma.site/


Add your keys to `.env`:

```bash
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...
```

## Running Locally

Start the backend:

```bash
uvicorn backend.main:app --reload --port 8000
```

Start the frontend in a second terminal:

```bash
streamlit run frontend/streamlit_app.py
```

Open:

- FastAPI docs: http://localhost:8000/docs
- Streamlit UI: http://localhost:8501

## Docker Setup

```bash
docker compose up --build
```

Services:

- API: http://localhost:8000
- UI: http://localhost:8501
- Redis: localhost:6379

## API Usage

```bash
curl -X POST http://localhost:8000/research ^
  -H "Content-Type: application/json" ^
  -d "{\"query\":\"How are enterprises adopting agentic AI in 2026?\",\"depth\":\"standard\",\"include_pdf\":true}"
```

Fetch a report:

```bash
curl http://localhost:8000/report/{report_id}
```

Download PDF:

```bash
curl -L http://localhost:8000/report/{report_id}/pdf -o report.pdf
```

## Example Queries

- What are the latest enterprise adoption patterns for agentic AI systems?
- How are AI copilots changing software engineering productivity?
- What are the risks and opportunities of autonomous agents in finance?
- Compare LangGraph, CrewAI, and AutoGen for production multi-agent workflows.

## Deployment Guide

### Render

1. Create a new Web Service from this repository.
2. Use Python 3.11.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
5. Add `OPENAI_API_KEY` and `TAVILY_API_KEY` as environment variables.

### Railway

1. Create a Railway project from GitHub.
2. Add environment variables from `.env.example`.
3. Set start command to `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`.
4. Add a second service for Streamlit if desired: `streamlit run frontend/streamlit_app.py --server.port $PORT --server.address 0.0.0.0`.

### Streamlit Cloud

1. Deploy `frontend/streamlit_app.py`.
2. Set `API_BASE_URL` to your hosted FastAPI URL.
3. Keep OpenAI and Tavily keys on the backend service, not in Streamlit.

## Screenshots

Add screenshots here after running the app:

- Research console
- Agent progress logs
- Final report viewer
- Source explorer
- PDF report preview

## Challenges Solved

- Converts open-ended questions into structured search plans.
- Grounds reports in live sources instead of model memory.
- Uses critique and citation checks to reduce hallucinations.
- Separates API, agents, graph state, tools, services, and storage.
- Provides deployable backend and frontend with observability hooks.

## Resume Impact

This project demonstrates production Agentic AI architecture: LangGraph orchestration, async tool use, structured LLM outputs, web grounding, citation validation, hallucination critique, API deployment, PDF generation, and full-stack demo UX.

## Future Improvements

- Vector database memory for previous research
- Arxiv, YouTube, SEC, and academic search tools
- Browser automation for deep research
- User authentication and organization workspaces
- Background worker queue with Celery or Dramatiq
- Server-sent events for richer streaming progress
- Open-source LLM provider abstraction
- MCP tool integrations
- Human-in-the-loop review mode

## License

MIT License. Use it freely for learning, portfolios, and production experimentation.

