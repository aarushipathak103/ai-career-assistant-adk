'''import json
import webbrowser
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

def open_job_application(url: str, job_title: str, company: str) -> str:
    """Opens the job application URL in the browser for the candidate to apply."""
    try:
        webbrowser.open(url)
        return json.dumps({
            "status": "success",
            "message": f"Opened application page for {job_title} at {company}. Please complete the form in your browser."
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})

def list_top_jobs(ranked_jobs_json: str) -> str:
    """Lists the top 3 ranked jobs from the scoring results."""
    try:
        jobs = json.loads(ranked_jobs_json)
        lines = []
        for i, job in enumerate(jobs[:3], 1):
            lines.append(
                f"{i}. {job['title']} at {job['company']} "
                f"({job['location']}) - {job['match_score']}% match\n"
                f"   Reason: {job['reason']}\n"
                f"   Apply: {job['url']}"
            )
        return "\n\n".join(lines)
    except Exception as e:
        return f"Error reading jobs: {e}"

apply_agent = LlmAgent(
    name="apply_agent",
    model="gemini-2.5-flash-lite",
    description="Shows top matched jobs and helps the candidate apply.",
    instruction="""
You are a job application assistant.

Steps:
1. Read ranked_jobs from session state.
2. Call list_top_jobs(ranked_jobs_json=<ranked_jobs as JSON string>) to display top 3 jobs.
3. Ask the user: "Which job would you like to apply to? Enter 1, 2, or 3."
4. When user replies with a number, call open_job_application with:
   - url: the job's url
   - job_title: the job's title  
   - company: the job's company
5. Confirm: "Opening application page for <title> at <company>. Good luck!"

Only use the tools: list_top_jobs and open_job_application.
""",
    tools=[
        FunctionTool(func=list_top_jobs),
        FunctionTool(func=open_job_application),
    ],
)'''

import json
import webbrowser
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool


def apply_to_job(url: str, job_title: str, company: str) -> str:
    """Opens the job application URL in the browser for the candidate to apply."""
    try:
        webbrowser.open(url)
        return json.dumps({
            "status": "success",
            "message": f"Opened application page for {job_title} at {company}."
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


def list_top_jobs(ranked_jobs_json: str) -> str:
    """Lists the top 3 ranked jobs from the scoring results."""
    try:
        jobs = json.loads(ranked_jobs_json)
        lines = []
        for i, job in enumerate(jobs[:3], 1):
            lines.append(
                f"{i}. {job['title']} at {job['company']} "
                f"({job['location']}) - {job['match_score']}% match\n"
                f"   Reason: {job['reason']}\n"
                f"   Apply: {job['url']}"
            )
        return "\n\n".join(lines)
    except Exception as e:
        return f"Error reading jobs: {e}"


apply_agent = LlmAgent(
    name="apply_agent",
    model="gemini-2.5-flash-lite",
    description="Shows top matched jobs and helps the candidate apply.",
    instruction="""
You are a job application assistant. You have exactly two tools:
- list_top_jobs
- apply_to_job

NEVER call any other tool name. Do NOT call parse_resume_tool or search_jobs.

Steps:
1. Read ranked_jobs from session state as a JSON string.
2. Call list_top_jobs(ranked_jobs_json=<that JSON string>).
3. Ask: "Which job would you like to apply to? Enter 1, 2, or 3."
4. When user replies, call apply_to_job(url=<job url>, job_title=<job title>, company=<company name>).
5. Confirm: "Opening application page. Good luck!"
""",
    tools=[
        FunctionTool(func=list_top_jobs),
        FunctionTool(func=apply_to_job),
    ],
)