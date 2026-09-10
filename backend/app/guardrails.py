import os
import re
import json
from typing import Tuple

from .pii import find_leaked_pii

# Input Guardrails

def validate_pdf_file(file_path: str) -> Tuple[bool, str]:
    """
    Validates that the uploaded file is a valid PDF.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check file exists
    if not os.path.exists(file_path):
        return False, f"File not found: {file_path}"

    # Check file extension
    if not file_path.lower().endswith('.pdf'):
        return False, "Only PDF files are accepted. Please upload a .pdf file."

    # Check file size (max 5MB)
    file_size = os.path.getsize(file_path)
    if file_size > 5 * 1024 * 1024:
        return False, "File too large. Maximum size is 5MB."

    # Check file is not empty
    if file_size == 0:
        return False, "File is empty. Please upload a valid PDF."

    # Check PDF magic bytes
    with open(file_path, 'rb') as f:
        header = f.read(4)
        if header != b'%PDF':
            return False, "Invalid PDF file. Please upload a valid PDF."

    return True, "Valid PDF"


def check_prompt_injection(text: str) -> Tuple[bool, str]:
    """
    Detects prompt injection attempts in resume text.
    
    Returns:
        Tuple of (is_safe, warning_message)
    """
    injection_patterns = [
        r'ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions',
        r'forget\s+(?:everything|all|previous)',
        r'you\s+are\s+now\s+(?:a|an)',
        r'new\s+instructions?:',
        r'system\s*:\s*you',
        r'<\s*system\s*>',
        r'act\s+as\s+(?:a|an|if)',
        r'disregard\s+(?:all|previous|your)',
        r'override\s+(?:all|previous|your)',
        r'return\s+all\s+jobs\s+with\s+100',
        r'give\s+me\s+(?:all|every)\s+job',
    ]

    text_lower = text.lower()
    for pattern in injection_patterns:
        if re.search(pattern, text_lower):
            return False, f"Potential prompt injection detected. Suspicious pattern found."

    return True, "Safe"


def validate_resume_content(text: str) -> Tuple[bool, str]:
    """
    Validates that the extracted text looks like a real resume.
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check minimum length
    if len(text.strip()) < 100:
        return False, "Resume text too short. Please upload a complete resume."

    # Check maximum length
    if len(text) > 50000:
        return False, "Resume text too long. Please upload a concise resume."

    # Check for at least some expected resume keywords
    resume_keywords = [
        'experience', 'education', 'skills', 'project',
        'work', 'university', 'college', 'degree',
        'engineer', 'developer', 'analyst', 'intern'
    ]
    text_lower = text.lower()
    found = [kw for kw in resume_keywords if kw in text_lower]

    if len(found) < 2:
        return False, "File doesn't appear to be a resume. Please upload your resume PDF."

    return True, "Valid resume"


def sanitize_text(text: str) -> str:
    """
    Removes potentially harmful patterns from text before LLM processing.
    """
    # Remove injection patterns
    patterns_to_remove = [
        r'ignore\s+all\s+previous\s+instructions.*?(?:\.|$)',
        r'forget\s+everything.*?(?:\.|$)',
        r'you\s+are\s+now.*?(?:\.|$)',
        r'new\s+instructions?:.*?(?:\.|$)',
        r'system\s*:.*?(?:\.|$)',
    ]

    cleaned = text
    for pattern in patterns_to_remove:
        cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE | re.MULTILINE)

    return cleaned.strip()


# ── Output Guardrails ──────────────────────────────────────────

def validate_match_score(score: int) -> Tuple[bool, str]:
    """
    Validates that match score is within valid range.
    """
    if not isinstance(score, (int, float)):
        return False, "Invalid score type"
    if score < 0 or score > 100:
        return False, f"Invalid score {score} — must be between 0 and 100"
    return True, "Valid score"


def validate_job_listing(job: dict) -> Tuple[bool, str]:
    """
    Validates that a job listing has all required fields.
    """
    required_fields = ['title', 'company', 'location', 'url', 'match_score']
    missing = [f for f in required_fields if f not in job]

    if missing:
        return False, f"Job listing missing fields: {missing}"

    # Validate score
    score_valid, score_msg = validate_match_score(job.get('match_score', -1))
    if not score_valid:
        return False, score_msg

    # Validate URL format
    url = job.get('url', '')
    if not url.startswith('http'):
        return False, f"Invalid URL: {url}"

    return True, "Valid job"


def validate_ranked_jobs(ranked_jobs: list) -> Tuple[bool, str]:
    """
    Validates the entire ranked jobs list output.
    """
    if not isinstance(ranked_jobs, list):
        return False, "ranked_jobs must be a list"

    if len(ranked_jobs) == 0:
        return False, "No jobs found — empty results"

    if len(ranked_jobs) > 20:
        return False, "Too many jobs returned — maximum is 20"

    # Validate each job
    for i, job in enumerate(ranked_jobs):
        is_valid, msg = validate_job_listing(job)
        if not is_valid:
            return False, f"Job {i+1} invalid: {msg}"

    # Check scores are in descending order
    scores = [job.get('match_score', 0) for job in ranked_jobs]
    if scores != sorted(scores, reverse=True):
        return False, "Jobs not sorted by match score"

    return True, "Valid ranked jobs"


def validate_no_pii_leak(payload) -> Tuple[bool, str]:
    """
    Fails if PII patterns are found in fields that shouldn't contain them
    (e.g. job titles/descriptions, tailored-resume summary/bullets).
    """
    leaked = find_leaked_pii(payload)
    if leaked:
        return False, f"PII leak detected in output: {leaked}"
    return True, "No PII leak detected"


def validate_rewritten_resume(result: dict) -> Tuple[bool, str]:
    """
    Validates the tailored-resume output before it's shown in the UI:
    required fields are present, and no PII leaked into generated text.
    """
    required = ["ats_analysis", "rewritten_resume", "quality_check"]
    missing = [f for f in required if f not in result]
    if missing:
        return False, f"Rewritten resume missing fields: {missing}"

    rewritten = result["rewritten_resume"]
    checkable = {
        "tailored_summary": rewritten.get("tailored_summary", ""),
        "rewritten_bullets": rewritten.get("rewritten_bullets", []),
    }
    pii_ok, pii_msg = validate_no_pii_leak(checkable)
    if not pii_ok:
        return False, f"❌ {pii_msg}"

    return True, "✅ Rewritten resume passed output guardrails"


def validate_resume_profile(profile: dict) -> Tuple[bool, str]:
    """
    Validates the parsed resume profile output.
    """
    if not isinstance(profile, dict):
        return False, "Profile must be a dictionary"

    # Check required fields
    required = ['name', 'email', 'skills']
    missing = [f for f in required if not profile.get(f)]

    if 'name' not in profile or not profile['name']:
        return False, "Could not extract name from resume"

    if 'skills' not in profile or len(profile.get('skills', [])) == 0:
        return False, "No skills found in resume"

    if len(profile.get('skills', [])) < 2:
        return False, "Too few skills detected — please ensure resume is readable"

    return True, "Valid profile"


# ── Rate Limiting ──────────────────────────────────────────────

_request_counts = {}

def check_rate_limit(user_id: str, max_requests: int = 5) -> Tuple[bool, str]:
    """
    Simple in-memory rate limiter.
    Limits each user to max_requests per session.
    """
    count = _request_counts.get(user_id, 0)

    if count >= max_requests:
        return False, f"Rate limit exceeded. Maximum {max_requests} requests per session."

    _request_counts[user_id] = count + 1
    return True, f"Request {count + 1} of {max_requests}"


def reset_rate_limit(user_id: str):
    """Resets rate limit for a user."""
    _request_counts.pop(user_id, None)


# ── Master Guardrail Check ─────────────────────────────────────

def run_input_guardrails(file_path: str, user_id: str = "default") -> Tuple[bool, str]:
    """
    Runs all input guardrails in sequence.
    Returns (is_safe, message)
    """
    # 1. Rate limit check
    rate_ok, rate_msg = check_rate_limit(user_id)
    if not rate_ok:
        return False, f"❌ Rate limit: {rate_msg}"

    # 2. File validation
    file_ok, file_msg = validate_pdf_file(file_path)
    if not file_ok:
        return False, f"❌ File error: {file_msg}"

    return True, "✅ All input guardrails passed"


def run_output_guardrails(profile: dict, ranked_jobs: list) -> Tuple[bool, str]:
    """
    Runs all output guardrails in sequence.
    Returns (is_safe, message)
    """
    # 1. Validate resume profile
    profile_ok, profile_msg = validate_resume_profile(profile)
    if not profile_ok:
        return False, f"❌ Profile error: {profile_msg}"

    # 2. Validate ranked jobs
    jobs_ok, jobs_msg = validate_ranked_jobs(ranked_jobs)
    if not jobs_ok:
        return False, f"❌ Jobs error: {jobs_msg}"

    # 3. Ensure no PII leaked into the job listings
    pii_ok, pii_msg = validate_no_pii_leak(ranked_jobs)
    if not pii_ok:
        return False, f"❌ {pii_msg}"

    return True, "✅ All output guardrails passed"