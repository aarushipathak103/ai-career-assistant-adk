"""RoleRadar Streamlit UI.

Run from the project root:
    venv\\Scripts\\python.exe -m streamlit run frontend/streamlit_app.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.agents.resume_rewriter_agent import rewrite_full_resume
from backend.app.guardrails import run_output_guardrails, validate_rewritten_resume
from backend.app.matcher import match_jobs
from backend.app.nemo_guardrails import guard_bot_output
from backend.app.parser import parse_resume
from backend.app.pii import redact_profile

st.set_page_config(page_title="RoleRadar", page_icon="🎯", layout="wide")
st.title("🎯 RoleRadar")
st.caption("Private resume matching with PII masking and prompt-injection protection.")

with st.sidebar:
    st.header("Privacy controls")
    reveal_pii = st.checkbox("Show extracted contact details", value=False)
    st.caption("Contact data is masked by default and redacted before it is sent to agents.")
    st.divider()
    st.markdown("**Safety layers**")
    st.markdown(
        "- PDF/type validation\n"
        "- Prompt-injection checks\n"
        "- PII redaction\n"
        "- Optional NeMo Guardrails\n"
        "- Output schema validation"
    )

uploaded_file = st.file_uploader("Upload your resume (PDF, max 5 MB)", type=["pdf"])

if uploaded_file is not None:
    if uploaded_file.size > 5 * 1024 * 1024:
        st.error("This file is larger than 5 MB.")
        st.stop()

    if st.button("Analyze resume", type="primary"):
        suffix = Path(uploaded_file.name).suffix or ".pdf"
        with NamedTemporaryFile(delete=False, suffix=suffix) as temporary_file:
            temporary_file.write(uploaded_file.getvalue())
            temporary_path = temporary_file.name

        try:
            with st.spinner("Validating, masking sensitive data, and matching jobs…"):
                profile = parse_resume(temporary_path)
            if "error" in profile:
                st.error(profile["error"])
                st.stop()

            jobs = match_jobs(profile["skills"])

            output_ok, output_msg = run_output_guardrails(profile, jobs)
            if not output_ok:
                st.error(f"Results failed a safety check and were not shown: {output_msg}")
                st.stop()

            st.session_state["profile"] = profile
            st.session_state["jobs"] = jobs
        finally:
            Path(temporary_path).unlink(missing_ok=True)

if "profile" in st.session_state:
    profile = st.session_state["profile"]
    display_profile = profile if reveal_pii else redact_profile(profile)
    jobs = st.session_state["jobs"]

    left, right = st.columns([1, 2])
    with left:
        st.subheader("Candidate profile")
        st.write(f"**Name:** {display_profile.get('name') or 'Not detected'}")
        st.write(f"**Email:** {display_profile.get('email') or 'Not detected'}")
        st.write(f"**Phone:** {display_profile.get('phone') or 'Not detected'}")
        st.write(f"**Role:** {display_profile.get('job_title') or 'Not detected'}")
        st.write(f"**Experience:** {display_profile.get('years_of_experience', 0)} years")
        st.write("**Skills:** " + (", ".join(profile.get("skills", [])) or "Not detected"))
        st.success("Local safety checks passed. PII is masked in agent input.")

    with right:
        st.subheader("Top job matches")
        tailored_results = st.session_state.setdefault("tailored", {})

        for i, job in enumerate(jobs[:8]):
            job_key = f"{job['company']}::{job['title']}::{i}"

            st.markdown(f"### {job['title']} — {job['match_score']}%")
            st.write(f"{job['company']} · {job['location']}")
            st.caption("Matched skills: " + (", ".join(job["matched_skills"]) or "No direct keyword match"))
            st.link_button("Open application", job.get("url", "#"), disabled=not job.get("url"))

            if st.button("✍️ Tailor resume for this role", key=f"tailor_btn_{job_key}"):
                job_description = f"{job.get('description', '')} {job.get('required_skills', '')}".strip()
                with st.spinner("Rewriting resume for this role…"):
                    raw_result = rewrite_full_resume(
                        resume_profile_json=json.dumps(profile),
                        job_description=job_description,
                        company_name=job["company"],
                    )
                parsed_result = json.loads(raw_result)
                rewrite_ok, rewrite_msg = validate_rewritten_resume(parsed_result)
                if not rewrite_ok:
                    st.error(f"Tailored resume failed a safety check and was not shown: {rewrite_msg}")
                else:
                    rewritten = parsed_result["rewritten_resume"]
                    generated_text = rewritten["tailored_summary"] + "\n" + "\n".join(rewritten["rewritten_bullets"])
                    nemo_ok, nemo_msg = guard_bot_output(
                        f"Tailor my resume for {job['title']} at {job['company']}.",
                        generated_text,
                    )
                    if not nemo_ok:
                        st.error(f"Tailored resume failed a safety check and was not shown: {nemo_msg}")
                    else:
                        tailored_results[job_key] = parsed_result

            if job_key in tailored_results:
                result = tailored_results[job_key]
                if "error" in result:
                    st.error(result["error"])
                else:
                    ats = result["ats_analysis"]
                    rewritten = result["rewritten_resume"]
                    quality = result["quality_check"]

                    st.success(f"ATS match score: {ats['score']}%")
                    st.write("**Tailored summary:** " + rewritten["tailored_summary"])
                    st.write("**Prioritized skills:** " + ", ".join(rewritten["prioritized_skills"]))
                    st.write("**Rewritten bullets:**")
                    for bullet in rewritten["rewritten_bullets"]:
                        st.write(bullet)
                    if ats["missing_keywords"]:
                        st.caption("Missing ATS keywords: " + ", ".join(ats["missing_keywords"]))
                    if quality["cliches_found"]:
                        st.caption("Clichés flagged in job description: " + ", ".join(quality["cliches_found"]))

                    output_path = PROJECT_ROOT / result["output_path"]
                    if output_path.exists():
                        st.download_button(
                            "Download tailored resume",
                            data=output_path.read_bytes(),
                            file_name=output_path.name,
                            mime="application/pdf" if output_path.suffix == ".pdf" else "text/plain",
                            key=f"download_{job_key}",
                        )
                    else:
                        st.caption(result["pdf_status"])

            st.divider()
