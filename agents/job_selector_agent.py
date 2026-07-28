import json
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

def get_top_jobs(ranked_jobs_json: str) -> str:
    """
    Returns top 5 ranked jobs for user selection.

    Args:
        ranked_jobs_json: JSON string of ranked job listings.

    Returns:
        JSON string of top 5 jobs with index numbers.
    """
    try:
        jobs = json.loads(ranked_jobs_json) if isinstance(ranked_jobs_json, str) else ranked_jobs_json
        top_jobs = []
        for i, job in enumerate(jobs[:5], 1):
            top_jobs.append({
                "index":       i,
                "title":       job.get("title"),
                "company":     job.get("company"),
                "location":    job.get("location"),
                "match_score": job.get("match_score"),
                "reason":      job.get("reason"),
                "url":         job.get("url")
            })
        return json.dumps(top_jobs, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def select_job(ranked_jobs_json: str, job_index: int) -> str:
    """
    Selects a specific job from ranked list by index.

    Args:
        ranked_jobs_json: JSON string of ranked job listings.
        job_index: Index of job selected by user (1-5).

    Returns:
        JSON string of the selected job details.
    """
    try:
        jobs = json.loads(ranked_jobs_json) if isinstance(ranked_jobs_json, str) else ranked_jobs_json
        selected = jobs[job_index - 1]
        return json.dumps({
            "selected_job": selected,
            "message": f"Selected: {selected.get('title')} at {selected.get('company')}"
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


job_selector_agent = LlmAgent(
    name="job_selector_agent",
    model="gemini-2.5-flash-lite",
    description="Shows ranked jobs to user and lets them select one.",
    instruction="""
You are a job selection assistant.

Steps:
1. Read ranked_jobs from session state.
2. Call get_top_jobs(ranked_jobs_json=<ranked_jobs as JSON string>).
3. Display top 5 jobs clearly:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🏆 YOUR TOP JOB MATCHES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1️⃣  <title> at <company> — <match_score>% match
    📍 <location>
    💡 <reason>

2️⃣  <title> at <company> — <match_score>% match
    📍 <location>
    💡 <reason>

(continue for all 5)

4. Ask: "Which job would you like to tailor your resume for? Enter 1-5"

5. When user replies with a number, call select_job(ranked_jobs_json=<str>, job_index=<number>).

6. Confirm: "✅ Great choice! Tailoring your resume for <title> at <company>!"

Only use tools: get_top_jobs and select_job.
""",
    tools=[
        FunctionTool(func=get_top_jobs),
        FunctionTool(func=select_job),
    ],
    output_key="selected_job",
)