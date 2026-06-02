
import json, sys, os
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.jobs import JOB_LISTINGS

def search_jobs(job_title: str, skills: str) -> str:
    """Searches job listings for roles matching title and skills."""
    skills_list = [s.strip().lower() for s in skills.split(",")]
    matched = []
    for job in JOB_LISTINGS:
        job_text = " ".join([job.get("title",""), job.get("description",""), job.get("required_skills","")]).lower()
        skill_hits = sum(1 for skill in skills_list if skill in job_text)
        title_hits = sum(1 for word in job_title.lower().split() if word in job.get("title","").lower())
        total_score = skill_hits + (title_hits * 2)
        if total_score > 0:
            matched.append({**job, "_score": total_score})
    matched.sort(key=lambda x: x["_score"], reverse=True)
    result = matched[:15] if matched else JOB_LISTINGS[:15]
    for job in result:
        job.pop("_score", None)
    return json.dumps(result, indent=2)

job_search_agent = LlmAgent(
    name="job_search_agent",
    model="gemini-2.5-flash-lite",
    description="Searches for jobs matching the candidate profile.",
    instruction="""
You are a job search specialist.
Read job_title and skills from resume_profile in session state.
Convert skills list to a comma-separated string.
Call search_jobs(job_title=<title>, skills=<comma_separated_skills>).
Store results in session state under key job_listings.
Return: "Found <N> matching jobs for <title> role."
""",
    tools=[FunctionTool(func=search_jobs)],
    output_key="job_listings",
)
