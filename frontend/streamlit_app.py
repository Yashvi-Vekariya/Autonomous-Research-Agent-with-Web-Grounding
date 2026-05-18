"""Streamlit frontend for the Autonomous Research Agent."""

from __future__ import annotations

import os
from pathlib import Path

import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Autonomous Research Agent",
    page_icon="AR",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #0b1120; color: #e5e7eb; }
    div[data-testid="stSidebar"] { background: #111827; }
    .metric-card { border: 1px solid #263244; padding: 0.85rem; border-radius: 8px; background: #111827; }
    .source-card { border-left: 3px solid #38bdf8; padding: 0.7rem 1rem; margin: 0.5rem 0; background: #0f172a; }
    </style>
    """,
    unsafe_allow_html=True,
)


def run_research(query: str, depth: str, include_pdf: bool) -> dict:
    response = requests.post(
        f"{API_BASE_URL}/research",
        json={"query": query, "depth": depth, "include_pdf": include_pdf},
        timeout=180,
    )
    response.raise_for_status()
    return response.json()


with st.sidebar:
    st.title("Research Console")
    depth = st.selectbox("Research depth", ["quick", "standard", "deep"], index=1)
    include_pdf = st.toggle("Generate PDF", value=True)
    st.caption("Backend: " + API_BASE_URL)
    st.divider()
    st.subheader("Session History")
    history = st.session_state.setdefault("history", [])
    for item in history[-8:]:
        st.write(f"- {item['query'][:48]}")

st.title("Autonomous Research Agent with Web Grounding")
st.caption("LangGraph multi-agent orchestration with Tavily search, GPT-4o synthesis, critique, citations, and PDF export.")

query = st.text_area(
    "Research question",
    placeholder="Example: What are the latest enterprise adoption patterns for agentic AI systems?",
    height=110,
)

col_a, col_b, col_c = st.columns([1, 1, 3])
with col_a:
    submitted = st.button("Run research", type="primary", use_container_width=True)
with col_b:
    clear = st.button("Clear", use_container_width=True)

if clear:
    st.session_state.pop("latest", None)
    st.rerun()

if submitted and query:
    progress = st.progress(0, text="Planner agent preparing strategy")
    log_box = st.empty()
    stages = [
        "Planner agent decomposing the topic",
        "Search agent collecting web-grounded sources",
        "Synthesis agent writing the report",
        "Critique agent validating citations",
        "Final report generator packaging assets",
    ]
    for idx, stage in enumerate(stages, start=1):
        progress.progress(idx / len(stages), text=stage)
        log_box.info(stage)
    try:
        data = run_research(query, depth, include_pdf)
        st.session_state["latest"] = data
        st.session_state["history"].append({"query": query, "report_id": data["report_id"]})
        progress.progress(1.0, text="Research complete")
    except requests.RequestException as exc:
        st.error(f"Research request failed: {exc}")

latest = st.session_state.get("latest")
if latest and latest.get("report"):
    report = latest["report"]
    critique = report["critique"]
    st.divider()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Confidence", f"{critique['confidence_score']:.0%}")
    m2.metric("Sources", len(report["references"]))
    m3.metric("Duration", f"{report['duration_ms'] / 1000:.1f}s")
    m4.metric("Tokens", report["token_usage"]["total_tokens"])

    tab_report, tab_sources, tab_logs, tab_export = st.tabs(["Report", "Sources", "Agent Logs", "Export"])
    with tab_report:
        st.markdown(report["markdown"])
        if critique["unsupported_claims"]:
            with st.expander("Unsupported claims flagged by critique"):
                for claim in critique["unsupported_claims"]:
                    st.warning(claim)
    with tab_sources:
        for idx, source in enumerate(report["references"], start=1):
            st.markdown(
                f"""
                <div class="source-card">
                <strong>[{idx}] {source['title']}</strong><br/>
                Credibility: {source['credibility']:.2f}<br/>
                <a href="{source['url']}" target="_blank">{source['url']}</a><br/>
                {source['snippet']}
                </div>
                """,
                unsafe_allow_html=True,
            )
    with tab_logs:
        for log in report["logs"]:
            with st.expander(f"{log['node']} - {log['status']}"):
                st.write(log["message"])
                st.json(log.get("metadata", {}))
    with tab_export:
        st.download_button(
            "Download Markdown",
            data=report["markdown"],
            file_name=f"{report['id']}.md",
            mime="text/markdown",
            use_container_width=True,
        )
        if report.get("pdf_path"):
            pdf_url = f"{API_BASE_URL}/report/{report['id']}/pdf"
            st.link_button("Open PDF", pdf_url, use_container_width=True)
            pdf_path = Path(report["pdf_path"])
            if pdf_path.exists():
                st.download_button(
                    "Download PDF",
                    data=pdf_path.read_bytes(),
                    file_name=f"{report['id']}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

