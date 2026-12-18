# AURA 90-Second Demo Script

1. **Intro (0:00–0:15)**
   - Show the main chat page (`app.py`) running in **Offline mode** (no API key required).
   - Explain: *"AURA routes natural-language requests to real Python AI algorithms, checks every output with independent validation code, and logs a full Decision Trace."*

2. **Flagship Schedule Demo (0:15–0:45)**
   - Enter: `I have 4 assignments, 2 exams and 5 hours tomorrow. Make a schedule.`
   - Point out that AURA refuses to guess missing durations—it asks a follow-up and renders the inline **Schedule Details Form**.
   - Reply: `Assignments take 1h priority 3, exams take 2h priority 5 due 4h`
   - Show the validated schedule, **what fit vs what did not fit**, and expand the **Decision Trace** (`intent`, `tool`, `validated`, `timing_ms`).

3. **AI Playground & Task Planner (0:45–1:10)**
   - Open **AI Playground**: compare `BFS` (2 hops, cost 11) vs `A*` (3 hops, cost 6) on the Plotly graph, then trigger a **D* Lite** edge update and show cost parity with fresh `A*`.
   - Open **Task Planner** or **Probabilistic**: briefly highlight 30-seed benchmarks (`docs/BENCHMARKS.md`) and sum-to-1 validation.

4. **Consent-Gated Memory (1:10–1:30)**
   - Open **Memory**: show that personal info is never saved without checking the consent box (or approving in chat), and demonstrate per-item deletion.
