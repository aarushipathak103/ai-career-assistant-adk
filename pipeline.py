"""
pipeline.py
Step 5 — SequentialAgent pipeline (Google ADK)

Wires resume_parser_agent → job_search_agent → match_scorer_agent
into a single end-to-end pipeline. Session state flows automatically
between agents via output_key / input from state.

Run with:
    adk run pipeline.py                  # ADK Dev UI
    adk api_server pipeline.py           # REST API mode
"""

from google.adk.agents import SequentialAgent
from backend.agents.agent import root_agent
from backend.agents.resume_parser_agent import resume_parser_agent
from backend.agents.job_search_agent import job_search_agent
from backend.agents.job_search_agent import job_search_agent as match_scorer_agent


# ── Pipeline ───────────────────────────────────────────────────────────────────

if False:  # Superseded by backend.agents.agent; retained only as historical reference.
    autoapply_pipeline = SequentialAgent(
    name="autoapply_pipeline",
    description=(
        "End-to-end AutoApply AI pipeline: parses a resume PDF, searches for "
        "matching live jobs, and returns a ranked list with match scores."
    ),
    sub_agents=[
        resume_parser_agent,   # reads pdf_path → writes resume_profile
        job_search_agent,      # reads resume_profile → writes job_listings
        match_scorer_agent,    # reads resume_profile + job_listings → writes ranked_jobs
    ],
)

# ADK expects a variable named `root_agent` as the entry point
autoapply_pipeline = root_agent
