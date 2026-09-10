import json
import sys
import os
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.app.jobs import JOB_LISTINGS

def search_and_rank_jobs(resume_profile_json: str) -> str:
    """
    Searches job listings and ranks them against candidate resume profile.
    Combines job search and match scoring in one step.

    Args:
        resume_profile_json: JSON string of candidate parsed resume profile.

    Returns:
        JSON string of top 8 ranked jobs with match scores and reasons.
    """
    try:
        profile = json.loads(resume_profile_json) if isinstance(resume_profile_json, str) else resume_profile_json
    except:
        return json.dumps({"error": "Invalid profile JSON"})

    candidate_skills = [s.lower() for s in profile.get("skills", [])]
    candidate_years  = profile.get("years_of_experience", 0)
    candidate_title  = profile.get("job_title", "").lower()
    candidate_level  = "junior" if candidate_years <= 2 else "mid" if candidate_years <= 5 else "senior"

    scored = []
    for job in JOB_LISTINGS:
        job_text  = " ".join([
            job.get("title", ""),
            job.get("description", ""),
            job.get("required_skills", "")
        ]).lower()
        job_title = job.get("title", "").lower()

        # Skill match (50%)
        matched_skills = [s for s in candidate_skills if s in job_text]
        skill_score = min(len(matched_skills) / max(len(matched_skills)+2, 5), 1.0) * 100

        # Experience match (30%)
        job_level = (
            "senior" if any(w in job_title for w in ["senior","lead","principal"])
            else "junior" if any(w in job_title for w in ["junior","intern","associate"])
            else "mid"
        )
        level_diff = abs(
            ["junior","mid","senior"].index(candidate_level) -
            ["junior","mid","senior"].index(job_level)
        )
        exp_score = [100, 50, 0][level_diff]

        # Title match (20%)
        overlap     = set(candidate_title.split()) & set(job_title.split())
        title_score = (len(overlap) / max(len(set(candidate_title.split())), 1)) * 100

        final_score = int((skill_score*0.50) + (exp_score*0.30) + (title_score*0.20))

        scored.append({
            "title":       job.get("title"),
            "company":     job.get("company"),
            "location":    job.get("location"),
            "url":         job.get("url", ""),
            "description": job.get("description", ""),
            "required_skills": job.get("required_skills", ""),
            "match_score": final_score,
            "reason": (
                f"Matched {len(matched_skills)} skills. "
                f"{candidate_level} vs {job_level} role. "
                f"Title overlap: {', '.join(overlap) or 'none'}."
            )
        })

    scored.sort(key=lambda x: x["match_score"], reverse=True)
    return json.dumps(scored[:8], indent=2)


job_search_agent = LlmAgent(
    name="job_search_agent",
    model="gemini-2.5-flash-lite",
    description="Searches and ranks jobs matching candidate profile in one step.",
    instruction="""
You are a job search and matching specialist.

Steps:
1. Read resume_profile from session state.
2. Call search_and_rank_jobs(resume_profile_json=<resume_profile as JSON string>).
3. Store results in session state under key ranked_jobs.
4. Return: "Found and ranked <N> jobs. Top match: <title> at <company> — <score>% match."
""",
    tools=[FunctionTool(func=search_and_rank_jobs)],
    output_key="ranked_jobs",
)