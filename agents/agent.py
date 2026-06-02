#agent.py

from google.adk.agents import SequentialAgent, LlmAgent
from .resume_parser_agent import resume_parser_agent
from .job_search_agent import job_search_agent
from .match_scorer_agent import match_scorer_agent
from .apply_agent import apply_agent

root_agent = SequentialAgent(
    name="resume_pipeline_agent",
    description="Parses resume, finds jobs, scores matches, and helps apply.",
    sub_agents=[resume_parser_agent, job_search_agent, match_scorer_agent, apply_agent],
)