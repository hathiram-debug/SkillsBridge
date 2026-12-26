# SkillBridge AI: Dream Job, Missing Skills

A local hackathon MVP that compares PDF/text resumes against up to five job descriptions, normalizes common skill names, labels skills Have/Partially Have/Missing with resume snippets, prioritizes skills, and creates a week-by-week study plan.

## Setup

Requires Python 3.10+.

```bash
cd skillbridge_app
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 in your browser. Click **Load demo data** for a sample.

## How it works

- A dictionary normalizes aliases (for example, PostgreSQL and MySQL to SQL).
- It extracts skills from each pasted job description, or uses illustrative role presets.
- It finds skill mentions in the resume and shows nearby text as evidence.
- It heuristically labels a mention near project/action wording as **Have**; a bare mention as **Partially Have**; no mention as **Missing**.
- Required/preferred language near mentions and frequency across postings inform priority.
- Missing skills take an estimated 4 hours each, partial skills 2 hours, allocated to available weekly study hours.

## Important limitations

This is **not** an AI model yet. Keyword matching cannot verify actual proficiency, infer unstated skills, accurately handle every vague job description, or guarantee employer priorities. A project keyword near a skill is weak evidence and must be reviewed. Scanned PDFs need OCR (not included). The roadmap's hour estimates are illustrative, not personalized learning-duration predictions. No files are saved by the app, but resume data is sent to your own local Flask server for analysis. Do not expose the development server to the public internet. For deployment, turn off Flask debug mode and add appropriate privacy/security controls.

## Future upgrades

Integrate an LLM for structured resume/project evidence extraction and job requirement normalization, validate all AI claims against source snippets, add a database only with consent, and link curated learning resources.
