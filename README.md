# AURA — Autonomous Understanding & Reasoning Assistant

<p align="center">

**An Explainable Classical AI System for Intelligent Decision-Making**

*Ask. Reason. Optimize. Validate.*

</p>

AURA is an interactive AI assistant that converts natural-language requests into algorithmic solutions using **Classical Artificial Intelligence**.

It identifies user intent, selects appropriate algorithms, executes them in Python, independently validates the results, and explains its decisions through an inspectable **Decision Trace**.

Unlike conventional LLM-based chatbots, AURA performs its core reasoning using actual AI algorithms. Gemini is optional and used only for structured language extraction.

---

## ✨ Key Features

- **AI Assistant:** Natural-language interaction with intent recognition and structured extraction.
- **Task Planner:** Intelligent scheduling using Hill Climbing and Simulated Annealing.
- **AI Playground:** Interactive graph search and classical problem-solving algorithms.
- **Probabilistic Reasoning:** Bayesian Networks, Gaussian Mixture Models and Hidden Markov Models.
- **Memory Management:** Consent-based memory storage, preferences and session isolation.
- **Decision Trace:** Inspectable reasoning and independent result validation.

---

## 🖥️ Application Preview

Add your screenshots in `docs/screenshots/` and use the following layout.

### Home Dashboard

![AURA Home](docs/screenshots/home.png)

### AURA Chat & Decision Trace

![AURA Chat](docs/screenshots/chat.png)

### Task Planner

![Task Planner](docs/screenshots/task-planner.png)

### AI Playground

![AI Playground](docs/screenshots/ai-playground.png)

### Probabilistic Reasoning

![Probabilistic Reasoning](docs/screenshots/probabilistic.png)

### Memory Management

![Memory](docs/screenshots/memory.png)

---

## 🧠 AI Capabilities

| Module | Algorithms / Techniques |
|---|---|
| Graph Search | BFS, DFS, A*, IDS, D* Lite |
| Optimization | Hill Climbing, Simulated Annealing |
| Problem Solving | 8-Puzzle, Towers of Hanoi, Wumpus World |
| Bayesian AI | Bayesian Network with exact inference |
| Probabilistic Models | Gaussian Mixture Model (EM) |
| Sequential Models | HMM Forward & Viterbi |

### Independent Validation

Every algorithmic module includes separate validation mechanisms:

- **Graph Search:** Path validity, edge costs and reachability.
- **Scheduling:** Deadline, available-hours and overlap constraints.
- **8-Puzzle:** Legal move replay and inversion parity.
- **Hanoi:** Minimum move count verification.
- **Probabilistic AI:** Probability normalization, EM likelihood and Viterbi verification.
- **Memory:** Permission checks and database-level consent constraints.

---

## 🏗️ System Architecture

AURA follows a modular architecture separating AI orchestration, algorithm execution, services, visualization and UI.

```mermaid
flowchart TD
    A["Streamlit UI"]
    B["Agent Layer"]
    C["Intent Recognition"]
    D["Extraction + Pydantic"]
    E["Orchestrator"]
    F["AI Algorithm Layer"]
    G["Independent Validation"]
    H["Visualization - Plotly"]
    I["Decision Trace + Result"]
    J[("SQLite Database")]
    K["Optional Gemini API"]

    A --> B --> C --> D --> E
    D -.-> K
    E --> F --> G --> H --> I
    E --> J
    I --> A
```

### Project Structure

```text
AURA/
├── app.py
├── chatbot.py
├── config.py
├── requirements.txt
│
├── pages/
│   ├── 1_Task_Planner.py
│   ├── 2_AI_Playground.py
│   ├── 3_Probabilistic.py
│   └── 4_Memory.py
│
├── src/
│   ├── agent/
│   ├── algorithms/
│   │   ├── search/
│   │   ├── optimization/
│   │   ├── problem_solving/
│   │   └── probabilistic/
│   ├── services/
│   └── visualization/
│
├── scripts/
├── tests/
├── docs/
├── .env.example
└── README.md
```

---

## 📊 Benchmark Results

Results generated using `scripts/run_benchmarks.py`.

### Intent Classification

| Metric | Result |
|---|---:|
| Evaluation Samples | 114 |
| Correct Predictions | 109 |
| Accuracy | **95.61%** |

### Scheduling Optimization

30 fixed seeds, 10 tasks and an 8-hour scheduling budget.

| Metric | Hill Climbing | Simulated Annealing |
|---|---:|---:|
| Mean Fitness | 240.375 | **243.992** |
| Standard Deviation | 6.362 | **0.046** |
| Validated Runs | 30/30 | 30/30 |

**Head-to-head:** Simulated Annealing won 8 runs, Hill Climbing won 1, and 21 were ties.

### D* Lite vs A*

Both algorithms achieved a replanned path cost of **10.0**, with 5 nodes expanded in the tested campus graph scenario.

Detailed results: [`BENCHMARKS.md`](docs/BENCHMARKS.md).

---

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Language | Python 3.11+ |
| UI | Streamlit |
| Visualization | Plotly |
| Validation | Pydantic |
| AI Integration | Google Gemini API (Optional) |
| Database | SQLite |
| Testing | Pytest |
| Version Control | Git & GitHub |
| Deployment | Streamlit Community Cloud |

---

## 🚀 Getting Started

**1. Clone the repository**

```bash
git clone https://github.com/apoorva-shree/AURA.git
cd AURA
```

**2. Create a virtual environment**

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\Activate.ps1
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Run tests**

```bash
python -m pytest -v
```

**5. Launch AURA**

```bash
python -m streamlit run app.py
```

Open `http://localhost:8501` in your browser.

**Note:** Gemini API configuration is optional. Core algorithms work without an API key.

---

## ⚖️ Limitations

- Intent classification uses deterministic keyword and regex-based routing.
- Scheduling currently supports single-day, non-preemptive tasks.
- Simulated Annealing does not guarantee global optimality.
- 8-Puzzle implementation targets 3×3 configurations.
- Bayesian Networks use exact enumeration.
- GMM currently supports univariate distributions.

---

## 🔮 Future Scope

- Advanced natural-language understanding.
- Multi-day and dependency-aware scheduling.
- Approximate probabilistic inference.
- Expanded algorithm benchmarking.
- Voice-based interaction.

---

## 👩‍💻 Author

**Apoorva Shree**

[GitHub](https://github.com/apoorva-shree)

---

<p align="center">

**AURA — Ask Anything. Understand Everything.**

</p>
