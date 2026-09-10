import json
import sys
import os
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.app.parser import parse_resume

def parse_resume_tool(pdf_path: str) -> str:
    """Parses a resume PDF and returns JSON with name, email, phone, job_title, years_of_experience, skills."""
    data = parse_resume(pdf_path)
    data.pop("raw_text", None)
    return json.dumps(data, indent=2)

resume_parser_agent = LlmAgent(
    name="resume_parser_agent",
    model="gemini-2.5-flash-lite",
    description="Parses a PDF resume and extracts structured candidate information.",
    instruction="""
You are a resume parsing specialist.
When given a PDF file path:
1. Call parse_resume_tool with the exact file path provided.
2. Review the returned JSON.
3. If job_title is null, infer it from the skills list.
4. Return a summary: "Parsed resume for <name>. Found <N> skills. Role: <title>. Experience: <N> years."
Do NOT fabricate any information not present in the resume.
""",
    tools=[FunctionTool(func=parse_resume_tool)],
    output_key="resume_profile",
)