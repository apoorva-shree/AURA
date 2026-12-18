# AURA — Autonomous Understanding & Reasoning Assistant

AURA is a classical AI assistant that routes natural-language requests to **real Python AI algorithms**, checks every result with **independent validation code**, and explains the decision through an inspectable **Decision Trace**.

It is **not** an LLM chat wrapper: Gemini is optional and strictly confined to structured language extraction (`google-genai` + Pydantic schema validation with deterministic rule and form fallbacks). All graph search, scheduling optimization, puzzle solving, and probabilistic inference run deterministically in Python—even with no API key.

---

## Architecture

```mermaid
flowchart LR
    U[User Request / Streamlit UI] --> I[Intent Classifier]
    I --> E[Input Extractor]
    E -->|Optional & Schema-Gated| G[GeminiClient]
    E -->|Missing Key or Invalid JSON| F[Rule & Form Fallback]
    E --> O[Orchestrator & Tool Selection]
    O --> A[Pure Python AI Algorithms]
    A --> V[Independent Validators]
    V --> T[Decision Trace + Explanation]
    T --> D[(SQLite: messages, tasks, session_state, preferences, memories)]
```

### Strict Layer Separation
- `src/algorithms/` — Pure Python algorithms (`search/`, `optimization/`, `problem_solving/`, `probabilistic/`) with **zero** `streamlit` or `google-genai` imports (enforced by automated AST test).
- `src/agent/` — Intent routing (`intent.py`), Pydantic schema validation (`schemas.py`), extraction + fallbacks (`extraction.py`), orchestration (`orchestrator.py`), and `Assistant.respond(text) -> {reply, trace}` (`assistant.py`).
- `src/services/` — Service layer connecting UI pages to algorithms and SQLite (`task_service.py`, `search_playground_service.py`, `puzzle_service.py`, `probability_service.py`, `memory_service.py`, `session_service.py`).
- `src/visualization/` — Plotly figure builders (`graph_view.py`, `schedule_view.py`, `probability_view.py`).
- `app.py` & `pages/` — Streamlit UI (`1_Task_Planner.py`, `2_AI_Playground.py`, `3_Probabilistic.py`, `4_Memory.py`) containing zero algorithm logic.

---

## Implemented Capabilities

| Area | Implemented Modules | Independent Validation |
|---|---|---|
| **Graph Search** | `BFS`, `A*`, `DFS`, `IDS`, `D* Lite` (incremental replanning) | Edge-by-edge path check, summed cost check, independent reachability check |
| **Task Scheduling** | Task CRUD + `Hill Climbing` + `Simulated Annealing` | Non-overlap, `total_hours <= available_hours`, `end_hour <= deadline_hour`, EDF infeasibility check |
| **Language & Flagship Demo** | Pydantic `extra="forbid"` JSON validation + multi-turn follow-up + UI fallback form | Rejects malformed/out-of-range model JSON without `eval()`, falls back deterministically |
| **Problem Solving** | `8-Puzzle` (`A*` Manhattan + inversion parity), `Towers of Hanoi`, `Wumpus World` (percept-only) | Legal move replay, `2^n - 1` Hanoi count, Wumpus adjacency/safety check |
| **Probabilistic AI** | `BayesianNetwork` (Alarm), `1D GMM EM`, `HMM Forward & Viterbi` (Umbrella) | Sum-to-1 checks, non-decreasing EM log-likelihood, exact Viterbi path probability |
| **Memory & Isolation** | Preferences + consent-gated `memories` with view/delete controls | `PermissionError` & DB `CHECK (approved = 1)` prevent saving without consent |

---

## Measured Evidence

All measurements below are produced directly by [`scripts/run_benchmarks.py`](scripts/run_benchmarks.py) and stored in [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) and [`docs/benchmarks/latest_results.json`](docs/benchmarks/latest_results.json):

- **Held-out intent classification (`114` labelled sentences):** **95.61%** (`109 / 114` correct). The 5 misclassified queries (e.g., `"Run A* Manhattan on this 8 puzzle..."` matching `A*` before `8-puzzle`, and `"List approved memories"` / `"Delete all saved memories"` with extra adjectives) are documented in [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md).
- **Hill Climbing vs Simulated Annealing (`30` fixed seeds `0..29`, 10 tasks, `8.0h` budget):**
  - **Hill Climbing:** mean fitness `240.375`, median `244.0`, std `6.362`, range `226.0..244.0`, `30/30` validated.
  - **Simulated Annealing:** mean fitness `243.992`, median `244.0`, std `0.046`, range `243.75..244.0`, `30/30` validated.
  - **Head-to-head:** Simulated Annealing won `8`, Hill Climbing won `1`, Ties `21`.
- **D\* Lite incremental replanning vs fresh A\*:** After raising `Hostel -> Cafeteria` from `2` to `25` on the campus graph, D\* Lite replanned to cost `10.0` (`5` nodes expanded), matching a fresh `A*` run (`10.0`, `5` nodes expanded).

---

## Quickstart (Clean Clone)

Requires **Python 3.11+**. Works completely offline without an API key.

```bash
git clone <your-repo-url>
cd AURA
python -m venv .venv
```

Activate the virtual environment and install dependencies:

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

Run the test suite and benchmarks:

```bash
python -m pytest -v
python scripts/run_benchmarks.py --check
```

Launch the Streamlit app:

```bash
python -m streamlit run app.py
```

### Flagship Demo Prompt
Try this in the chat UI:
> `I have 4 assignments, 2 exams and 5 hours tomorrow. Make a schedule.`

AURA extracts 4 assignments, 2 exams, and 5 available hours, asks for missing durations/deadlines (or lets you submit the inline fallback form / say `"Assignments take 1h priority 3, exams take 2h priority 5 due 4h"`), optimizes the schedule, validates every constraint, and explains what fit and what did not.

---

## Optional Gemini Configuration & Deployment

- **Local optional Gemini:** Copy `.env.example` to `.env` and set `GEMINI_API_KEY` and `GEMINI_MODEL` (default `gemini-2.5-flash`). Never commit `.env`.
- **Public demo deployment (Streamlit Community Cloud):**
  - Add `GEMINI_API_KEY` (optional) and `GEMINI_MODEL` in Streamlit **App Secrets**.
  - Set `AURA_DEMO_ISOLATE_SESSIONS = "true"` in Streamlit **App Secrets** (or environment) so every public visitor gets an isolated per-browser `session_id` in `st.session_state` and never sees another visitor's chat, tasks, preferences, or memories.

---

## Known Limitations & Scope

- **Intent classifier:** Deterministic keyword/regex matching (`95.61%` on the held-out 114-sentence set) is fast and offline-safe, but sensitive to unseen phrasing or overlapping algorithm keywords (e.g., mentioning `A*` inside an `8-puzzle` prompt).
- **Task scheduler:** Single-day non-preemptive slots (`available_hours <= 24`, no task precedence DAG); Simulated Annealing does not prove global optimality.
- **8-Puzzle & BN scaling:** 8-puzzle A\* targets 3x3 boards; `BayesianNetwork` uses exact enumeration ($O(d^N)$), intended for small-to-medium interpretable graphs rather than large networks.
- **1D GMM EM:** Fits univariate Gaussian mixtures only (`reg_covar` prevents variance collapse, converges to local log-likelihood optima).
- **Out of scope:** React, FastAPI, PostgreSQL, voice input/output, and external third-party integrations.
