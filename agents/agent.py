from google.adk.agents import SequentialAgent
from .resume_parser_agent import resume_parser_agent
from .job_search_agent import job_search_agent
from .job_selector_agent import job_selector_agent
from .resume_rewriter_agent import resume_rewriter_agent
from .apply_agent import apply_agent

root_agent = SequentialAgent(
    name="resume_pipeline_agent",
    description="5-agent career assistant — parse, search+rank, select, tailor, apply.",
    sub_agents=[
        resume_parser_agent,    # Agent 1 — parse resume
        job_search_agent,       # Agent 2 — search + rank jobs
        job_selector_agent,     # Agent 3 — user picks job
        resume_rewriter_agent,  # Agent 4 — tailor resume + PDF
        apply_agent,            # Agent 5 — apply
    ],
)