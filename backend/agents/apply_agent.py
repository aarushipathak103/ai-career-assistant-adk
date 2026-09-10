import json
import webbrowser
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

def open_job_application(url: str, job_title: str, company: str) -> str:
    """Opens the job application URL in the browser.

    Args:
        url: The job application URL to open.
        job_title: Title of the job being applied to.
        company: Company name of the job.

    Returns:
        JSON string confirming the application page was opened.
    """
    try:
        webbrowser.open(url)
        return json.dumps({
            "status": "success",
            "message": f"Opened {job_title} at {company}!"
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


def get_selected_job(selected_job_json: str) -> str:
    """Gets details of the job selected by the user.

    Args:
        selected_job_json: JSON string of the selected job from session state.

    Returns:
        JSON string with job title, company, url and match score.
    """
    try:
        data = json.loads(selected_job_json) if isinstance(selected_job_json, str) else selected_job_json
        job  = data.get("selected_job", data)
        return json.dumps({
            "title":       job.get("title"),
            "company":     job.get("company"),
            "url":         job.get("url"),
            "match_score": job.get("match_score")
        })
    except Exception as e:
        return json.dumps({"error": str(e)})


apply_agent = LlmAgent(
    name="apply_agent",
    model="gemini-2.5-flash-lite",
    description="Helps candidate apply to their selected job.",
    instruction="""
You are a job application assistant.

Steps:
1. Read selected_job from session state.
2. Call get_selected_job(selected_job_json=<selected_job as JSON string>).
3. Show job details:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚀 READY TO APPLY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 Job: <title>
🏢 Company: <company>
🎯 Match: <match_score>%

4. Ask: "Shall I open the application page? (yes/no)"

5. If yes, call open_job_application with:
   - url: the job url
   - job_title: the job title
   - company: the company name

6. Confirm:
"✅ Application page opened for <title> at <company>!
📄 Your tailored resume is ready at: resumes/tailored_resume.pdf
Good luck Aarushi! 🌟"

IMPORTANT:
Only use these exact tool names:
- get_selected_job
- open_job_application

Never use any other tool name.
""",
    tools=[
        FunctionTool(func=get_selected_job),
        FunctionTool(func=open_job_application),
    ],
)