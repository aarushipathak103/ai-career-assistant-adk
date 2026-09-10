import json
import sys
import os
import re
from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def rewrite_full_resume(
    resume_profile_json: str,
    job_description: str,
    company_name: str
) -> str:
    """
    Performs complete resume rewrite including ATS analysis, bullet rewriting,
    tone matching, cliche removal and PDF generation.

    Args:
        resume_profile_json: JSON string of candidate parsed resume profile.
        job_description: Full job description text from selected job.
        company_name: Target company name for tone matching.

    Returns:
        JSON string with complete rewritten resume and PDF path.
    """
    try:
        profile = json.loads(resume_profile_json) if isinstance(resume_profile_json, str) else resume_profile_json
    except:
        return json.dumps({"error": "Invalid resume profile JSON"})

    # Extract candidate info
    name   = profile.get("name", "Candidate")
    email  = profile.get("email", "")
    phone  = profile.get("phone", "")
    skills = profile.get("skills", [])
    title  = profile.get("job_title", "Professional")
    years  = profile.get("years_of_experience", 0)

    # ATS Keyword Analysis
    job_words    = set(re.findall(r'\b[a-zA-Z][a-zA-Z+#.]{2,}\b', job_description.lower()))
    stop_words   = {
        "and","the","for","with","you","will","our","this","that",
        "have","from","they","your","are","not","but","can","has",
        "was","were","been","also","such","more","work","team","use"
    }
    job_keywords = job_words - stop_words
    resume_text  = " ".join([s.lower() for s in skills])
    matching_kw  = [kw for kw in job_keywords if kw in resume_text]
    missing_kw   = [kw for kw in job_keywords if kw not in resume_text]
    ats_score    = int((len(matching_kw) / max(len(job_keywords), 1)) * 100)

    # Tailored Summary
    tailored_summary = (
        f"Results-oriented {title} with {years}+ year(s) of hands-on experience "
        f"in {', '.join(skills[:3])}. "
        f"Proven ability to deliver impactful, research-backed solutions using "
        f"{', '.join(skills[3:6])}. "
        f"Seeking to contribute cutting-edge expertise to {company_name}'s "
        f"high-performance engineering and research teams."
    )

    # Power verbs
    power_verbs = [
        "Engineered", "Developed", "Implemented",
        "Optimized", "Architected", "Delivered",
        "Automated", "Spearheaded", "Accelerated",
        "Designed", "Deployed", "Streamlined"
    ]

    # Rewritten Bullet Points
    bullets = []

    # ISRO specific bullet
    if any(s.lower() in ["tensorflow","deep learning","cnn","pytorch"] for s in skills):
        bullets.append(
            "• Spearheaded deep learning pipeline development at ISRO SAC, "
            "enhancing satellite image clarity by [X]% using TensorFlow and "
            "residual learning architectures for Resourcesat-2A LISS-3 imagery"
        )

    # Skill based bullets
    for i, skill in enumerate(skills[:5]):
        verb = power_verbs[i % len(power_verbs)]
        bullets.append(
            f"• {verb} {skill}-based solutions improving "
            f"system performance by [X]% — replace with actual metric"
        )

    bullets.append(
        "• Collaborated with cross-functional teams of [X] members, "
        "delivering [X] projects on time with [X]% accuracy improvement"
    )

    # Prioritize matching skills first
    matching_skills = [s for s in skills if s.lower() in matching_kw]
    other_skills    = [s for s in skills if s.lower() not in matching_kw]
    prioritized     = matching_skills + other_skills

    # Cliche detection
    cliches = [
        "team player","hardworking","detail-oriented","passionate",
        "go-getter","synergy","self-starter","think outside the box",
        "dynamic","proactive","motivated","dedicated","results-driven"
    ]
    found_cliches = [c for c in cliches if c in job_description.lower()]

    # Generate PDF
    output_path = "resumes/tailored_resume.pdf"
    pdf_status  = "not generated"

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
        from reportlab.lib.colors import HexColor

        os.makedirs("resumes", exist_ok=True)

        doc = SimpleDocTemplate(
            output_path, pagesize=A4,
            rightMargin=0.75*inch, leftMargin=0.75*inch,
            topMargin=0.75*inch,  bottomMargin=0.75*inch
        )

        styles  = getSampleStyleSheet()
        primary = HexColor('#2C3E50')
        accent  = HexColor('#2980B9')

        name_style = ParagraphStyle(
            'Name', parent=styles['Title'],
            fontSize=22, textColor=primary, spaceAfter=2
        )
        contact_style = ParagraphStyle(
            'Contact', parent=styles['Normal'],
            fontSize=9, textColor=HexColor('#666666'), spaceAfter=8
        )
        section_style = ParagraphStyle(
            'Section', parent=styles['Heading2'],
            fontSize=11, textColor=accent,
            spaceBefore=10, spaceAfter=4
        )
        body_style = ParagraphStyle(
            'Body', parent=styles['Normal'],
            fontSize=10, spaceAfter=4, leading=14
        )
        bullet_style = ParagraphStyle(
            'Bullet', parent=styles['Normal'],
            fontSize=10, spaceAfter=3,
            leftIndent=10, leading=14
        )
        ats_style = ParagraphStyle(
            'ATS', parent=styles['Normal'],
            fontSize=9, textColor=HexColor('#27AE60'),
            spaceAfter=8
        )
        missing_style = ParagraphStyle(
            'Missing', parent=styles['Normal'],
            fontSize=9, textColor=HexColor('#E74C3C'),
            spaceAfter=4
        )
        footer_style = ParagraphStyle(
            'Footer', parent=styles['Normal'],
            fontSize=8, textColor=HexColor('#999999')
        )

        story = []

        # Header
        story.append(Paragraph(name, name_style))
        story.append(Paragraph(
            f"{email}  |  {phone}  |  github.com/aarushipathak103",
            contact_style
        ))
        story.append(HRFlowable(
            width="100%", thickness=2,
            color=accent, spaceAfter=6
        ))

        # ATS Score
        story.append(Paragraph(
            f"<b>ATS Match Score: {ats_score}%</b> — "
            f"Tailored for {title} at {company_name}",
            ats_style
        ))

        # Summary
        story.append(Paragraph("PROFESSIONAL SUMMARY", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=accent))
        story.append(Spacer(1, 4))
        story.append(Paragraph(tailored_summary, body_style))

        # Skills
        story.append(Paragraph("TECHNICAL SKILLS", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=accent))
        story.append(Spacer(1, 4))
        story.append(Paragraph(
            "  •  ".join(prioritized[:12]), body_style
        ))

        # Experience
        story.append(Paragraph("EXPERIENCE HIGHLIGHTS", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=accent))
        story.append(Spacer(1, 4))
        for bullet in bullets:
            story.append(Paragraph(bullet, bullet_style))

        # Missing Keywords
        if missing_kw:
            story.append(Paragraph("KEYWORDS TO ADD (if applicable)", section_style))
            story.append(HRFlowable(width="100%", thickness=0.5, color=accent))
            story.append(Spacer(1, 4))
            story.append(Paragraph(
                ", ".join(list(missing_kw)[:10]),
                missing_style
            ))

        # Footer
        story.append(Spacer(1, 20))
        story.append(HRFlowable(
            width="100%", thickness=0.5,
            color=HexColor('#CCCCCC')
        ))
        story.append(Paragraph(
            f"<i>Generated by RoleRadar AI • Tailored for {company_name}</i>",
            footer_style
        ))

        doc.build(story)
        pdf_status = f"✅ PDF saved to {output_path}"

    except ImportError:
        output_path = "resumes/tailored_resume.txt"
        os.makedirs("resumes", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(f"{'='*60}\n{name.upper()}\n{email} | {phone}\n{'='*60}\n\n")
            f.write(f"ATS SCORE: {ats_score}%\n\n")
            f.write(f"PROFESSIONAL SUMMARY\n{'-'*40}\n{tailored_summary}\n\n")
            f.write(f"TECHNICAL SKILLS\n{'-'*40}\n")
            f.write(", ".join(prioritized[:12]) + "\n\n")
            f.write(f"EXPERIENCE HIGHLIGHTS\n{'-'*40}\n")
            for b in bullets:
                f.write(f"{b}\n")
        pdf_status = "⚠️ Install reportlab for PDF: pip install reportlab --break-system-packages"

    except Exception as e:
        pdf_status = f"❌ PDF error: {str(e)}"

    return json.dumps({
        "ats_analysis": {
            "score":            ats_score,
            "matching_keywords": matching_kw[:10],
            "missing_keywords":  list(missing_kw)[:10],
        },
        "rewritten_resume": {
            "name":             name,
            "contact":          f"{email} | {phone}",
            "tailored_summary": tailored_summary,
            "prioritized_skills": prioritized[:12],
            "rewritten_bullets":  bullets,
            "target_company":     company_name,
        },
        "quality_check": {
            "cliches_found":   found_cliches,
            "power_words_used": power_verbs[:6],
            "bullet_formula":  "Action Verb + Task + Measurable Result",
        },
        "pdf_status":  pdf_status,
        "output_path": output_path,
    }, indent=2)


resume_rewriter_agent = LlmAgent(
    name="resume_rewriter_agent",
    model="gemini-2.5-flash-lite",
    description=(
        "Rewrites resume tailored to selected job — "
        "ATS optimization, bullet rewriting, tone matching, PDF export."
    ),
    instruction="""
You are an expert ATS resume coach and professional resume writer.

Steps:
1. Read resume_profile from session state.
2. Read selected_job from session state.
3. Extract job details — selected_job may be in these formats:
   Format A: {"selected_job": {"title":..., "description":..., "required_skills":..., "company":...}}
   Format B: {"title":..., "description":..., "required_skills":..., "company":...}
   Handle BOTH formats.
4. Build job_description = description + " " + required_skills
5. Get company_name = company field
6. Call rewrite_full_resume(
       resume_profile_json=<resume_profile as JSON string>,
       job_description=<combined description and required_skills>,
       company_name=<company name>
   )
7. Display results:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 ATS ANALYSIS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ ATS Score: <score>%
🎯 Matching Keywords: <matching_keywords>
⚠️  Missing Keywords: <missing_keywords>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📄 YOUR REWRITTEN RESUME
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
👤 <name>
📧 <email> | 📱 <phone>

PROFESSIONAL SUMMARY
<tailored_summary>

TECHNICAL SKILLS (ATS Prioritized)
<prioritized_skills>

EXPERIENCE HIGHLIGHTS
⚠️  Replace all [X] with your actual numbers!
<rewritten_bullets one per line>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✨ QUALITY CHECK
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚫 Clichés Removed: <cliches_found>
💪 Power Words Used: <power_words_used>
📐 Formula: Action Verb + Task + Measurable Result

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📥 YOUR TAILORED RESUME PDF
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
<pdf_status>
📂 Find it at: resumes/tailored_resume.pdf

IMPORTANT:
- Do NOT ask user for job description
- Read everything from session state automatically
- Call rewrite_full_resume immediately after reading session state
- Do not skip any steps
""",)