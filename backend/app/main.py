"""
main.py — FastAPI backend integrated with ADK pipeline

Routes:
  GET  /                    health check
  POST /upload-resume/      parse resume only (existing behaviour)
  POST /recommend-jobs/     run full ADK pipeline, return ranked jobs
  GET  /results/{session}   fetch ranked_jobs from a session (polling)
"""

import os
import uuid
import shutil

from fastapi import FastAPI, UploadFile, File
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

from backend.app.parser import parse_resume
from backend.app.matcher import match_jobs          # keep old rule-based matcher
from backend.app.guardrails import run_output_guardrails
from pipeline import autoapply_pipeline    # ADK pipeline


app = FastAPI()

# ── ADK session service (in-memory; swap for DatabaseSessionService in prod) ──
session_service = InMemorySessionService()
APP_NAME = "autoapply_ai"

RESUME_DIR = "resumes"
os.makedirs(RESUME_DIR, exist_ok=True)


# ── Helpers ────────────────────────────────────────────────────────────────────

def save_upload(file: UploadFile) -> str:
    file_path = os.path.join(RESUME_DIR, file.filename)
    with open(file_path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)
    return file_path


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/")
def home():
    return {"message": "AutoApply AI Backend Running"}


@app.post("/upload-resume/")
async def upload_resume(file: UploadFile = File(...)):
    """Parse resume only — returns structured profile (no job search)."""
    file_path = save_upload(file)
    parsed_data = parse_resume(file_path)
    return parsed_data


@app.post("/recommend-jobs/")
async def recommend_jobs(file: UploadFile = File(...)):
    """
    OLD rule-based endpoint — kept for backward compatibility.
    Uses the static JOBS list from app.jobs.
    """
    file_path = save_upload(file)
    parsed_data = parse_resume(file_path)
    if "error" in parsed_data:
        return {"error": parsed_data["error"]}

    recommendations = match_jobs(parsed_data["skills"])

    output_ok, output_msg = run_output_guardrails(parsed_data, recommendations)
    if not output_ok:
        return {"error": f"Results failed a safety check: {output_msg}"}

    return {
        "user_skills": parsed_data["skills"],
        "recommended_jobs": recommendations,
    }


@app.post("/run-pipeline/")
async def run_pipeline(file: UploadFile = File(...)):
    """
    NEW — runs the full ADK SequentialAgent pipeline:
      Resume Parser → Job Search → Match Scorer

    Returns a session_id. Poll /results/{session_id} for ranked_jobs.
    The pipeline runs synchronously here (fine for dev/demo).
    For production, offload to a background task with Celery or FastAPI BackgroundTasks.
    """
    file_path = save_upload(file)

    # Create a new ADK session for this request
    session_id = str(uuid.uuid4())
    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id="user",
        session_id=session_id,
    )

    # Seed session state with the PDF path so the first agent can find it
    session.state["pdf_path"] = file_path

    # Run the pipeline
    runner = Runner(
        agent=autoapply_pipeline,
        app_name=APP_NAME,
        session_service=session_service,
    )

    user_message = genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=f"Process resume at: {file_path}")]
    )

    final_response = ""
    async for event in runner.run_async(
        user_id="user",
        session_id=session_id,
        new_message=user_message,
    ):
        if event.is_final_response() and event.content:
            for part in event.content.parts:
                if part.text:
                    final_response += part.text

    # Retrieve ranked_jobs written to session state by match_scorer_agent
    updated_session = await session_service.get_session(
        app_name=APP_NAME,
        user_id="user",
        session_id=session_id,
    )
    ranked_jobs = updated_session.state.get("ranked_jobs", [])

    return {
        "session_id": session_id,
        "summary": final_response,
        "ranked_jobs": ranked_jobs,
    }


@app.get("/results/{session_id}")
async def get_results(session_id: str):
    """Fetch ranked_jobs from a completed pipeline session."""
    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id="user",
        session_id=session_id,
    )
    if not session:
        return {"error": "Session not found"}
    return {
        "resume_profile": session.state.get("resume_profile"),
        "job_listings":   session.state.get("job_listings"),
        "ranked_jobs":    session.state.get("ranked_jobs"),
    }