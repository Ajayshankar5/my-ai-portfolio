import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import APIError, AuthenticationError, Groq, RateLimitError

load_dotenv()

MODEL_NAME = "openai/gpt-oss-120b"
BASE_DIR = Path(__file__).resolve().parent
PROMPT_PATH = BASE_DIR / "prompts" / "study_plan_prompt.txt"
DEFAULT_CSV_PATH = BASE_DIR / "data" / "sample_marks.csv"
BANNED_TERMS = ["weak student", "poor student", "failing student", "bad at", "dumb", "lazy"]


def get_groq_api_key() -> str | None:
    """Read GROQ_API_KEY from st.secrets first, falling back to environment variables."""
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY")


def load_prompt_template() -> str:
    if not PROMPT_PATH.exists():
        raise FileNotFoundError(f"Prompt file missing at {PROMPT_PATH}")
    return PROMPT_PATH.read_text(encoding="utf-8")


def analyze_student_row(row: pd.Series, subject_cols: list[str]) -> dict:
    """Compute all counts, totals, averages, and filters using pandas."""
    marks_series = pd.to_numeric(row[subject_cols], errors="coerce")
    valid_marks = marks_series.dropna()
    missing_subjects = marks_series[marks_series.isna()].index.tolist()

    total_marks = float(valid_marks.sum()) if not valid_marks.empty else 0.0
    average_marks = round(float(valid_marks.mean()), 2) if not valid_marks.empty else 0.0
    lowest_subject = str(valid_marks.idxmin()) if not valid_marks.empty else "None"
    highest_subject = str(valid_marks.idxmax()) if not valid_marks.empty else "None"

    return {
        "student_id": str(row.get("student_id", "N/A")),
        "student_name": str(row.get("student_name", "Student")),
        "subject_marks": {k: (None if pd.isna(v) else float(v)) for k, v in marks_series.items()},
        "missing_subjects": missing_subjects,
        "subjects_completed": int(valid_marks.count()),
        "total_marks": total_marks,
        "average_marks": average_marks,
        "lowest_subject": lowest_subject,
        "highest_subject": highest_subject,
    }


def validate_and_parse_plan(raw_text: str) -> tuple[dict | None, str | None]:
    """Validate JSON structure and responsible AI language constraints."""
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON returned by AI: {exc}"

    required_keys = {"student_id", "student_name", "summary", "strengths", "focus_areas", "weekly_plan"}
    missing = required_keys - set(data.keys())
    if missing:
        return None, f"AI response missing required JSON fields: {', '.join(sorted(missing))}"

    serialized_lower = json.dumps(data).lower()
    for term in BANNED_TERMS:
        if term in serialized_lower:
            return None, f"Responsible AI filter triggered: disallowed label '{term}' detected."

    return data, None


def generate_study_plan(api_key: str, stats: dict, prompt_template: str) -> tuple[dict | None, str | None]:
    """Send ONLY the single student's computed row metrics to Groq."""
    replacements = {
        "{student_id}": str(stats["student_id"]),
        "{student_name}": str(stats["student_name"]),
        "{subject_marks_json}": json.dumps(stats["subject_marks"]),
        "{missing_subjects}": ", ".join(stats["missing_subjects"]) if stats["missing_subjects"] else "None",
        "{total_marks}": str(stats["total_marks"]),
        "{average_marks}": str(stats["average_marks"]),
        "{lowest_subject}": str(stats["lowest_subject"]),
        "{highest_subject}": str(stats["highest_subject"]),
    }

    prompt = prompt_template
    for placeholder, value in replacements.items():
        prompt = prompt.replace(placeholder, value)

    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You output strictly valid JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or ""
        return validate_and_parse_plan(content)
    except AuthenticationError:
        return None, "Authentication failed: Invalid GROQ_API_KEY. Check st.secrets or .env."
    except RateLimitError:
        return None, "Groq API rate limit reached. Please wait a moment and try again."
    except APIError as exc:
        return None, f"Groq API error: {exc}"
    except Exception as exc:
        return None, f"Unexpected error calling Groq: {exc}"


def main() -> None:
    st.set_page_config(page_title="AI Student Study Planner", layout="wide")
    st.title("Personalized Student Study Planner")
    st.caption(f"Deterministic Pandas Analytics + Groq LLM ({MODEL_NAME})")

    api_key = get_groq_api_key()
    if not api_key:
        st.error("GROQ_API_KEY not found. Configure it in Streamlit Secrets or a local .env file.")
        st.stop()

    uploaded_file = st.file_uploader("Upload Student Marks CSV (or use default sample CSV)", type=["csv"])
    try:
        if uploaded_file is not None:
            df = pd.read_csv(uploaded_file)
        elif DEFAULT_CSV_PATH.exists():
            df = pd.read_csv(DEFAULT_CSV_PATH)
        else:
            st.error("No CSV uploaded and data/sample_marks.csv was not found.")
            st.stop()
    except Exception as exc:
        st.error(f"Failed to read CSV file: {exc}")
        st.stop()

    if df.empty:
        st.warning("The uploaded CSV is empty. Please provide at least one student record.")
        st.stop()

    id_cols = [c for c in ["student_id", "student_name"] if c in df.columns]
    subject_cols = [c for c in df.columns if c not in id_cols]

    if "student_name" not in df.columns or not subject_cols:
        st.error("CSV must contain 'student_name' and at least one subject marks column.")
        st.stop()

    # Pandas cohort-level metrics
    numeric_df = df[subject_cols].apply(pd.to_numeric, errors="coerce")
    df["Total"] = numeric_df.sum(axis=1)
    df["Average"] = numeric_df.mean(axis=1).round(2)

    st.subheader("Cohort Overview (Computed via Pandas)")
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Students", int(len(df)))
    c2.metric("Class Average", round(float(df["Average"].mean()), 2))
    c3.metric("Records with Missing Marks", int(numeric_df.isna().any(axis=1).sum()))
    st.dataframe(df, use_container_width=True)

    st.subheader("Generate Individual Study Plan")
    selected_name = st.selectbox("Select Student", df["student_name"].tolist())
    selected_row = df[df["student_name"] == selected_name].iloc[0]
    student_stats = analyze_student_row(selected_row, subject_cols)

    st.json(student_stats)

    if st.button("Generate Study Plan", type="primary"):
        with st.spinner("Generating structured study plan via Groq..."):
            template = load_prompt_template()
            plan, error = generate_study_plan(api_key, student_stats, template)

        if error:
            st.error(error)
        elif plan:
            st.success(f"Study plan generated for {plan['student_name']}")
            st.write(f"**Summary:** {plan['summary']}")

            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown("**Strengths**")
                for item in plan["strengths"]:
                    st.markdown(f"- {item}")
            with col_b:
                st.markdown("**Focus Areas**")
                for item in plan["focus_areas"]:
                    st.markdown(f"- {item}")

            st.markdown("**Weekly Study Schedule**")
            st.table(pd.DataFrame(plan["weekly_plan"]))

            with st.expander("View Raw Validated JSON Output"):
                st.json(plan)


if __name__ == "__main__":
    main()
