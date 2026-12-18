# AURA Project Rules (for coding agents)

- **One phase at a time**: Plan, wait for approval, implement, test with `python -m pytest`, report results, and stop.
- **Extend existing code**: Do not rewrite working modules without a clear reason.
- **Never fake results**: Never fake tool results, tests, or benchmarks. Unbuilt features must state they are not built.
- **Strict layer separation**: Keep `src/algorithms/` completely free of `streamlit` and `google-genai` imports. Keep UI files free of algorithm logic.
- **Secrets safety**: Never hardcode or log API keys, and never commit `.env` or secrets to Git. Use `.env` locally and Streamlit secrets when deployed.
- **Input/model safety**: Never `eval()` or execute user or model text. Validate model output against a fixed schema.
- **Code clarity**: Add type hints and short docstrings (documenting inputs, assumptions, complexity, and limitations for every algorithm). Prefer simple code the owner can explain in an interview.
