# app/matcher.py

from app.jobs import JOBS


def match_jobs(user_skills):

    matched_jobs = []

    for job in JOBS:

        matched_skills = []

        for skill in job["skills"]:

            if skill in user_skills:
                matched_skills.append(skill)

        score = int(
            (len(matched_skills) / len(job["skills"])) * 100
        )

        job_result = {
            "title": job["title"],
            "company": job["company"],
            "location": job["location"],
            "match_score": score,
            "matched_skills": matched_skills
        }

        matched_jobs.append(job_result)

    matched_jobs.sort(
        key=lambda x: x["match_score"],
        reverse=True
    )

    return matched_jobs