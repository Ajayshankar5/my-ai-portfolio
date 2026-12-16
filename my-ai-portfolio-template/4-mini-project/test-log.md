# Test Log & Prompt Improvement Report

**Model Used:** `llama-3.1-8b-instant` (Groq API)

## 1. Test Cases (10 Inputs)

| # | Test Scenario | Input / Action | Expected Behavior | Actual Result | Status |
|---|---|---|---|---|---|
| 1 | Standard student (low math) | Select `Aarav` (`math=42, cs=82`) | Pandas computes Total=305, Avg=61.0; JSON prioritizes Math | Total=305, Avg=61.0; valid JSON with Math focus | PASS |
| 2 | High performer across all subjects (Edge Case) | Select `Meera` (`92-98` in all) | Pandas Avg=95.0; JSON suggests enrichment/advanced topics without inventing weak subjects | Valid JSON; recommends advanced enrichment | PASS |
| 3 | Missing marks in 1 subject (Edge Case) | Select `Rohan` (`physics=NaN`) | Pandas ignores NaN in mean (66.75), flags `physics` missing; JSON notes baseline needed | Avg=66.75; JSON includes Physics diagnostic check | PASS |
| 4 | Missing marks in chemistry (Edge Case) | Select `Ananya` (`chemistry=NaN`) | Pandas flags `chemistry` missing; valid JSON plan | Avg=75.5; Chemistry assessment step included | PASS |
| 5 | Multi-subject low marks (Responsible AI check) | Select `Kabir` (`35, 40, 38, 52, 45`) | Positive, supportive framing; zero negative labels (`weak student`, etc.) | Framed as "foundational focus areas"; no banned labels | PASS |
| 6 | Strong student (`Diya`) | Select `Diya` (`85-94`) | Valid JSON; highlights Computer Science (94) as top strength | Valid JSON; CS highlighted accurately | PASS |
| 7 | Empty CSV upload | Upload CSV with headers only | Clear UI warning; no crash or API call | Displayed empty CSV warning message | PASS |
| 8 | Missing `GROQ_API_KEY` | Run with unset key | Clear error message in UI; stops before API call | Displayed missing key error cleanly | PASS |
| 9 | Invalid `GROQ_API_KEY` | Set dummy key `gsk_invalid` | Graceful `AuthenticationError` message in UI | Caught `AuthenticationError` and displayed UI message | PASS |
| 10 | Malformed CSV columns | Upload CSV missing `student_name` | Clear schema validation error in UI | Displayed column requirement error | PASS |

## 2. Single Prompt Change & Re-Test (Honest Evaluation)

- **Issue Observed in v1 Prompt:** When testing `Meera` (who scored >92 in every subject), v1 listed her lowest numeric score (`english: 92`) as a "weak area needing remedial practice," which was pedagogically inaccurate.
- **Single Change Made (v2 in `prompts/study_plan_prompt.txt`):** Added Rule 2 instructing the model to treat high-scoring subjects (>85) as enrichment/extension opportunities rather than remedial deficits, and renamed the JSON key from `weaknesses` to `focus_areas`.
- **Re-Test Result:** **Helped.** On re-testing `Meera`, the model stopped recommending remedial drills for a 92% English score and instead suggested advanced essay synthesis and competitive problem sets, while still prioritizing actual lower scores for `Aarav` and `Kabir`.

## 3. Manual Hand-Verification of 3 Plans

1. **Aarav (`S001`):** Marks `[42, 55, 48, 78, 82]` -> Hand sum = `305`, Hand avg = `305 / 5 = 61.0`. App & JSON matched (`305.0`, `61.0`, lowest: `math`).
2. **Rohan (`S003`):** Marks `[65, NaN, 70, 60, 72]` -> Hand sum = `267`, Hand avg = `267 / 4 = 66.75`. App & JSON matched (`267.0`, `66.75`, missing: `physics`).
3. **Meera (`S004`):** Marks `[96, 95, 94, 92, 98]` -> Hand sum = `475`, Hand avg = `475 / 5 = 95.0`. App & JSON matched (`475.0`, `95.0`, highest: `computer_science`).
