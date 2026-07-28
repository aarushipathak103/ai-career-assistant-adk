import fitz
import re
import spacy

nlp = spacy.load("en_core_web_sm")

SKILLS = [
    "Python", "SQL", "Machine Learning", "Deep Learning",
    "React", "JavaScript", "HTML", "CSS", "FastAPI", "Flask",
    "Pandas", "NumPy", "TensorFlow", "PyTorch", "Docker",
    "Kubernetes", "AWS", "GCP", "Azure", "Git", "TypeScript",
    "Node.js", "MongoDB", "PostgreSQL", "Redis", "GraphQL",
    "Django", "Scikit-learn", "Matplotlib", "Seaborn", "REST APIs",
    "MySQL", "C", "C++",
]

TITLE_KEYWORDS = [
    "software engineer", "data scientist", "ml engineer",
    "backend developer", "frontend developer", "full stack developer",
    "devops engineer", "data analyst", "ai engineer",
    "machine learning engineer", "product manager", "tech lead",
    "research intern", "data engineer", "research analyst",
    "business analyst", "intern", "developer",
]


def extract_text_from_pdf(pdf_path: str) -> str:
    text = ""
    doc = fitz.open(pdf_path)
    for page in doc:
        text += page.get_text()
    return text


def extract_email(text: str) -> str | None:
    match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    return match.group() if match else None


def extract_phone(text: str) -> str | None:
    match = re.search(r"(\+?[\d][\d\s\-().]{7,}\d)", text)
    return match.group().strip() if match else None


def extract_skills(text: str) -> list[str]:
    found = []
    for skill in SKILLS:
        if skill.lower() in text.lower():
            found.append(skill)
    return list(set(found))


def extract_name(text: str) -> str | None:
    # Try spaCy on first line only
    first_line = text.strip().splitlines()[0].strip()
    doc = nlp(first_line)
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text.strip()
    # Fallback: use first line directly if it looks like a name
    if first_line and len(first_line.split()) <= 5 and not re.search(r'[@\d|]', first_line):
        return first_line
    return None


def extract_job_title(text: str) -> str | None:
    snippet = text[:1500].lower()
    for title in TITLE_KEYWORDS:
        if title in snippet:
            return title.title()
    return None


def extract_years_of_experience(text: str) -> int:
    # Pattern 1: explicit mention
    explicit = re.search(
        r"(\d+)\+?\s+years?\s+of\s+(?:experience|exp)",
        text, re.IGNORECASE,
    )
    if explicit:
        return int(explicit.group(1))

    # Pattern 2: look for experience/work section years only
    import datetime
    current_year = datetime.datetime.now().year
    exp_section = re.search(r'experience(.*?)(?:education|skills|projects)',
                            text, re.IGNORECASE | re.DOTALL)
    search_text = exp_section.group(1) if exp_section else text
    search_text = re.sub(r'\bPresent\b', str(current_year), search_text, flags=re.IGNORECASE)
    years_found = set(re.findall(r"\b(20[0-2]\d)\b", search_text))
    if len(years_found) >= 2:
        year_list = sorted(int(y) for y in years_found)
        return year_list[-1] - year_list[0]
    return 0
def parse_resume(pdf_path: str) -> dict:
    # Run input guardrails
    from app.guardrails import validate_pdf_file, check_prompt_injection, validate_resume_content, sanitize_text
    
    # Validate PDF
    is_valid, msg = validate_pdf_file(pdf_path)
    if not is_valid:
        return {"error": msg}
    
    text = extract_text_from_pdf(pdf_path)
    
    # Check prompt injection
    is_safe, safety_msg = check_prompt_injection(text)
    if not is_safe:
        return {"error": f"Security check failed: {safety_msg}"}
    
    # Validate resume content
    is_resume, resume_msg = validate_resume_content(text)
    if not is_resume:
        return {"error": resume_msg}
    
    # Sanitize text before processing
    text = sanitize_text(text)
    
    return {
        "name":                extract_name(text),
        "email":               extract_email(text),
        "phone":               extract_phone(text),
        "job_title":           extract_job_title(text),
        "years_of_experience": extract_years_of_experience(text),
        "skills":              extract_skills(text),
        "raw_text":            text[:2000],
    }


    text = extract_text_from_pdf(pdf_path)
    return {
        "name":                extract_name(text),
        "email":               extract_email(text),
        "phone":               extract_phone(text),
        "job_title":           extract_job_title(text),
        "years_of_experience": extract_years_of_experience(text),
        "skills":              extract_skills(text),
        "raw_text":            text[:2000],
    }