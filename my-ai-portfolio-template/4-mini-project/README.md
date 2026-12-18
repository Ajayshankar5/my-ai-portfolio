# Personalized Student Study Planner

A Streamlit web application that analyzes student exam scores deterministically with `pandas` and generates structured, supportive weekly study plans via the Groq API.

## Live App
- **Streamlit Community Cloud:** `https://my-ai-portfolio-44gxkqzvj3niynfwssz7xg.streamlit.app/`

## Problem & Dataset Source
- **Problem:** Teachers and students need actionable, encouraging study schedules tailored to individual performance without risking LLM arithmetic hallucinations or exposing full class datasets.
- **Dataset Source:** Synthetic classroom dataset (`data/sample_marks.csv`) created specifically for this project containing 6 fictional students across 5 subjects, including edge cases for missing marks (`NaN`) and high-achieving students. No real personal or confidential data is included.

## AI Workflow & Prompts
1. **Deterministic Preprocessing (`pandas`):** `app.py` loads the CSV, computes cohort totals/averages, filters a single selected student's row, identifies missing subjects, and calculates exact `total_marks`, `average_marks`, `lowest_subject`, and `highest_subject`.
2. **Minimal Data Scoping:** Only the selected student's single-row summary dictionary is injected into `prompts/study_plan_prompt.txt`—the full CSV is never sent to the LLM.
3. **Structured Generation (`Groq`):** Calls the Groq Chat Completions API with `response_format={"type": "json_object"}` and validates schema keys and language safety before rendering.

## Model Used
- **`llama-3.1-8b-instant`** via Groq API.

## Test Results & Prompt Improvement
- Executed 10 test cases covering standard profiles, missing marks (`Rohan`, `Ananya`), all-subject high scorers (`Meera`), empty/malformed CSVs, and API key errors. All 10 passed (see `test-log.md`).
- **Prompt Iteration:** Replaced the `weaknesses` field with `focus_areas` and added explicit instructions against labeling >85% scores as remedial deficits. Re-testing confirmed more accurate enrichment recommendations for top performers.

## Responsible AI Checks
- **Non-stigmatizing Language:** Prompt rules and a post-generation keyword filter block negative labels (`"weak student"`, `"poor student"`, `"failing student"`).
- **Manual Audit:** 3 generated JSON plans (`Aarav`, `Rohan`, `Meera`) were hand-verified against `data/sample_marks.csv` for 100% numerical accuracy.
- **Privacy & Secrets:** Zero real student PII is stored in the repo; `GROQ_API_KEY` is loaded strictly via `st.secrets` or `.env`.
