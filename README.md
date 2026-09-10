# 🤖 RoleRadar — AI Career Assistant

> A 5-agent AI pipeline that parses resumes, finds matching jobs, rewrites your resume for ATS, and helps you apply — powered by Google ADK and Gemini 2.5.

---

## 🚀 Demo Flow

```
Upload Resume → Parse → Search Jobs → Rank → Select → Rewrite Resume → Apply
```

---

## 🏗️ Architecture — 5 Agent Pipeline

```
Agent 1: resume_parser_agent   → PyMuPDF + spaCy NER
Agent 2: job_search_agent      → Search + Score (50/30/20 formula)
Agent 3: job_selector_agent    → User picks preferred job
Agent 4: resume_rewriter_agent → ATS optimization + PDF export
Agent 5: apply_agent           → Opens application page
```

All agents communicate through **ADK Session State** as shared memory.

---

## 🛠️ Tech Stack

| Technology | Purpose |
|-----------|---------|
| Google ADK | Multi-agent orchestration |
| Gemini 2.5 Flash Lite | LLM brain for all agents |
| PyMuPDF (fitz) | PDF text extraction |
| spaCy NER | Named entity recognition |
| FastAPI | REST API backend |
| ReportLab | PDF generation |
| Python 3.12 | Core language |

---

## 📁 Project Structure

```
├── agents/
│   ├── agent.py                 ← Root SequentialAgent
│   ├── resume_parser_agent.py   ← Agent 1
│   ├── job_search_agent.py      ← Agent 2
│   ├── job_selector_agent.py    ← Agent 3
│   ├── resume_rewriter_agent.py ← Agent 4
│   └── apply_agent.py           ← Agent 5
├── app/
│   ├── parser.py                ← NLP extraction engine
│   ├── jobs.py                  ← 20 curated job listings
│   ├── guardrails.py            ← Security + validation
│   ├── matcher.py               ← Rule-based fallback
│   └── main.py                  ← FastAPI backend
├── .env                         ← API key (not committed)
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup

### 1. Clone the repo
```bash
git clone https://github.com/aarushipathak103/ai-career-assistant-adk.git
cd ai-career-assistant-adk
```

### Streamlit UI and privacy rails

Run the local UI from the project root:

```bash
streamlit run frontend/streamlit_app.py
```

The interface masks email and phone values by default. Before resume text is
sent to an agent, the app blocks known prompt-injection patterns and redacts
email addresses, phone numbers, Aadhaar numbers, PAN values, and card-like
numbers.

To enable the optional NeMo Guardrails runtime, install the extra dependency
and point it to the included configuration:

```powershell
venv\Scripts\python.exe -m pip install -r requirements-extra.txt
$env:NEMO_GUARDRAILS_CONFIG = "$PWD\backend\config\nemo_guardrails"
streamlit run frontend/streamlit_app.py
```

### 2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
pip install reportlab
```

### 4. Add API key
Create `.env` file:
```
GOOGLE_API_KEY=your_gemini_api_key_here
```
Get free key at: https://aistudio.google.com/apikey

### 5. Add your resume
Place your PDF in `resumes/` folder.

### 6. Run
```bash
adk web
```
Open http://127.0.0.1:8000 and type:
```
Process resume at: resumes/your_resume.pdf
```

---

## 🤖 Agent Details

### Agent 1 — resume_parser_agent
- Extracts text using **PyMuPDF**
- Detects name using **spaCy NER**
- Finds email, phone via **regex**
- Matches 34 skills via **keyword matching**
- Saves to session state as `resume_profile`

### Agent 2 — job_search_agent
- Searches 20 curated job listings
- Scores each job using weighted formula:
  - **50%** skill match
  - **30%** experience level match
  - **20%** title relevance
- Saves top 8 as `ranked_jobs`

### Agent 3 — job_selector_agent
- Shows top 5 ranked jobs
- User selects preferred job (1-5)
- Saves selection as `selected_job`

### Agent 4 — resume_rewriter_agent
- ATS keyword gap analysis
- Rewrites bullets: **Action Verb + Task + Result**
- Removes clichés, adds power words
- Generates tailored **PDF resume**
- Saves as `tailored_resume`

### Agent 5 — apply_agent
- Reads selected job from session state
- Opens career page in browser

---

## 🛡️ Guardrails

| Guardrail | What it catches |
|-----------|----------------|
| PDF validation | Wrong file type, size, empty |
| Prompt injection | Malicious instructions in resume |
| Resume validation | Non-resume files |
| Score validation | Scores outside 0-100 |
| Job listing validation | Missing fields, invalid URLs |
| Rate limiting | Too many requests per session |

---

## 📊 Sample Output

```
✅ Parsed: Aarushi Pathak — 23 skills, Research Intern
✅ Found: 12 matching jobs
✅ Top match: ML Research Intern at IIT Bombay — 90%
✅ Resume rewritten and saved to resumes/tailored_resume.pdf
✅ Application page opened!
```

---

## 🔌 FastAPI Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/upload-resume/` | POST | Parse resume only |
| `/recommend-jobs/` | POST | Rule-based matching |
| `/run-pipeline/` | POST | Full ADK pipeline |
| `/results/{session_id}` | GET | Fetch results |

---

## 🔄 Session State Flow

```
Agent 1 writes → resume_profile
Agent 2 reads resume_profile → writes ranked_jobs
Agent 3 reads ranked_jobs → writes selected_job
Agent 4 reads resume_profile + selected_job → writes tailored_resume
Agent 5 reads selected_job → opens application URL
```

---

## 🚀 Future Improvements

- Replace static job listings with live LinkedIn/Naukri API
- Add RAG with ChromaDB for semantic job search
- Add cover letter generator agent
- Deploy on Google Cloud Run
- Add user authentication
- Add database for persistent session storage

---

## 👩‍💻 Author

**Aarushi Pathak** — B.Tech CSE, Shri Vaishnav Vidyapeeth Vishwavidyalaya, Indore

- GitHub: [@aarushipathak103](https://github.com/aarushipathak103)
- Email: aarushipathak366@gmail.com
- LinkedIn: [linkedin.com/in/aarushi-pathak-5544542b2](https://www.linkedin.com/in/aarushi-pathak-5544542b2)

---

## ⭐ If you found this useful, give it a star!
