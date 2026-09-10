# app/matcher.py

from .jobs import JOB_LISTINGS


def match_jobs(user_skills):

    matched_jobs = []

    for job in JOB_LISTINGS:

        job_skills = job.get("required_skills", "").split()

        matched_skills = []

        for skill in job_skills:

            if skill in user_skills:
                matched_skills.append(skill)

        score = int(
            (len(matched_skills) / max(len(job_skills), 1)) * 100
        )

        job_result = {
            "title": job["title"],
            "company": job["company"],
            "location": job["location"],
            "url": job.get("url", ""),
            "description": job.get("description", ""),
            "required_skills": job.get("required_skills", ""),
            "match_score": score,
            "matched_skills": matched_skills
        }

        matched_jobs.append(job_result)

    matched_jobs.sort(
        key=lambda x: x["match_score"],
        reverse=True
    )

    return matched_jobs
