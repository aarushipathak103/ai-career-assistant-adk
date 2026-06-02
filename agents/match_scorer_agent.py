
import json, sys, os
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def score_jobs(resume_profile_json: str, job_listings_json: str) -> str:
    """Scores and ranks job listings against the candidate resume profile."""
    try:
        profile = json.loads(resume_profile_json)
        listings = json.loads(job_listings_json)
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Invalid JSON: {e}"})

    candidate_skills = [s.lower() for s in profile.get("skills", [])]
    candidate_years = profile.get("years_of_experience", 0)
    candidate_title = profile.get("job_title", "").lower()
    candidate_level = "junior" if candidate_years <= 2 else "mid" if candidate_years <= 5 else "senior"

    scored = []
    for job in listings:
        job_text = " ".join([job.get("title",""), job.get("description",""), job.get("required_skills","")]).lower()
        job_title = job.get("title","").lower()
        matched_skills = [s for s in candidate_skills if s in job_text]
        skill_score = min(len(matched_skills) / max(len(matched_skills)+2, 5), 1.0) * 100
        job_level = "senior" if any(w in job_title for w in ["senior","lead","principal"]) else "junior" if any(w in job_title for w in ["junior","intern","associate"]) else "mid"
        level_diff = abs(["junior","mid","senior"].index(candidate_level) - ["junior","mid","senior"].index(job_level))
        exp_score = [100, 50, 0][level_diff]
        overlap = set(candidate_title.split()) & set(job_title.split())
        title_score = (len(overlap) / max(len(set(candidate_title.split())), 1)) * 100
        final_score = int((skill_score * 0.50) + (exp_score * 0.30) + (title_score * 0.20))
        scored.append({
            "title": job.get("title"),
            "company": job.get("company"),
            "location": job.get("location"),
            "url": job.get("url",""),
            "match_score": final_score,
            "reason": f"Matched {len(matched_skills)} skills. {candidate_level} vs {job_level} role. Title overlap: {', '.join(overlap) or 'none'}.",
        })
    scored.sort(key=lambda x: x["match_score"], reverse=True)
    return json.dumps(scored[:8], indent=2)

match_scorer_agent = LlmAgent(
    name="match_scorer_agent",
    model="gemini-2.5-flash-lite",
    description="Scores and ranks job listings against the candidate resume profile.",
    instruction="""
You are a job-candidate matching expert.
Read resume_profile from session state and convert to JSON string.
Read job_listings from session state and convert to JSON string.
Call score_jobs(resume_profile_json=<str>, job_listings_json=<str>).
Present top 3 results clearly.
Store full ranked list in session state under key ranked_jobs.
Return: "Top match: <title> at <company> - <score>% match."
""",
    tools=[FunctionTool(func=score_jobs)],
    output_key="ranked_jobs",
)
