# AURA — Autonomous Understanding & Reasoning Assistant

\<p align="center">

**An Explainable Classical AI System for Intelligent Decision-Making**

*Ask. Reason. Optimize. Validate.*

\</p>

AURA is an interactive AI assistant that transforms natural-language requests into **real algorithmic solutions using classical Artificial Intelligence techniques**.

Unlike conventional AI chatbots that primarily generate text, AURA identifies the problem, selects an appropriate algorithm, executes it in Python, independently validates the result, and presents its reasoning through an inspectable **Decision Trace**.

From intelligent task scheduling and graph search to probabilistic inference and constraint-based problem solving, AURA brings multiple classical AI techniques together in one unified application.

**The core philosophy:** An AI system should not just provide an answer. It should be able to explain how it reached that answer and demonstrate that the result is valid.

---

## ✨ What Makes AURA Different?

- **Algorithm-driven intelligence:** Executes actual classical AI algorithms rather than simulating intelligence through chatbot responses.
- **Explainable decisions:** Provides an inspectable Decision Trace showing how a problem was interpreted and solved.
- **Independent validation:** Every algorithmic result is checked using separate validation logic.
- **Natural-language interaction:** Converts user requests into structured problem representations using optional Gemini integration or deterministic fallbacks.
- **Interactive experimentation:** Allows users to explore algorithms, modify inputs, and observe their behavior.
- **Offline-capable architecture:** Core algorithms and application functionality work without a Gemini API key.

---

## 🖥️ Application Overview

AURA provides six interconnected experiences through a unified interface.

| Module                      | Functionality                                                                                          |
| --------------------------- | ------------------------------------------------------------------------------------------------------ |
| **Home**                    | Central dashboard introducing AURA and its capabilities.                                               |
| **AURA Chat**               | Natural-language interface for interacting with the AI assistant and requesting intelligent solutions. |
| **Task Planner**            | Creates, manages, and optimizes schedules using Hill Climbing and Simulated Annealing.                 |
| **AI Playground**           | Interactive environment for experimenting with graph-search algorithms and problem-solving techniques. |
| **Probabilistic Reasoning** | Explores Bayesian Networks, Gaussian Mixture Models, and Hidden Markov Models.                         |
| **Memory**                  | Manages user preferences and consent-based saved memories.                                             |

---

## 🧠 Core AI Capabilities

### 1. Intelligent Graph Search

AURA implements multiple search strategies for navigating graph-based problems.

| Algorithm                        | Purpose                                                          |
| -------------------------------- | ---------------------------------------------------------------- |
| Breadth-First Search (BFS)       | Finds shortest paths in unweighted graphs.                       |
| Depth-First Search (DFS)         | Explores graph branches systematically.                          |
| A\* Search                       | Finds cost-efficient paths using heuristic guidance.             |
| Iterative Deepening Search (IDS) | Combines depth-limited exploration with increasing search depth. |
| D\* Lite                         | Supports incremental replanning when graph conditions change.    |

**Interactive capabilities:**

- Select search algorithms.
- Configure graph-based problems.
- Visualize explored nodes and final paths.
- Inspect path costs and algorithm execution results.
- Compare search behavior.

**Independent validation:**

- Edge-by-edge path verification.
- Independent path-cost calculation.
- Reachability verification.

### 2. Intelligent Task Scheduling

The Task Planner converts scheduling requirements into optimization problems.

**Implemented algorithms:**

- **Hill Climbing:** Iteratively improves a candidate schedule using neighboring solutions.
- **Simulated Annealing:** Explores alternative schedules while allowing controlled acceptance of worse solutions to reduce local-optimum trapping.

**Features:**

- Task creation and management.
- Duration, priority, and deadline configuration.
- Available-hours constraints.
- Schedule generation and optimization.
- Optimized schedule visualization.
- Identification of tasks that cannot fit within available time.

**Independent validation:**

- No overlapping tasks.
- Total scheduled hours cannot exceed available hours.
- Task completion must respect deadlines.
- Earliest Deadline First (EDF) infeasibility checks.

### 3. Problem Solving

AURA implements classical AI problem-solving techniques for structured environments.

| Problem         | Implemented Technique                     |
| --------------- | ----------------------------------------- |
| 8-Puzzle        | A\* Search with Manhattan Distance        |
| Towers of Hanoi | Recursive problem decomposition           |
| Wumpus World    | Percept-based reasoning and safety checks |

**Validation mechanisms:**

- Legal move replay for 8-Puzzle.
- Inversion parity checks for solvability.
- Verification of the minimum Hanoi move count using (2^n-1).
- Wumpus World adjacency and safety validation.

### 4. Probabilistic Reasoning

AURA provides an interactive environment for exploring uncertainty and probabilistic inference.

**Bayesian Networks**

- Implements an Alarm Network example.
- Performs exact probabilistic inference through enumeration.
- Demonstrates conditional probability and dependency relationships.

**Gaussian Mixture Models (GMM)**

- Implements the Expectation-Maximization (EM) algorithm.
- Performs univariate Gaussian mixture fitting.
- Demonstrates iterative parameter estimation and convergence.

**Hidden Markov Models (HMM)**

- Implements the Forward algorithm.
- Implements the Viterbi algorithm.
- Uses an Umbrella World example to demonstrate hidden-state inference.

**Independent validation:**

- Probability normalization checks.
- Non-decreasing EM log-likelihood checks.
- Viterbi path probability verification.

### 5. Natural-Language Understanding & Decision Trace

AURA accepts natural-language requests and converts them into structured inputs that can be processed by its algorithmic modules.

The processing pipeline includes:

1. Intent identification.
2. Structured information extraction.
3. Pydantic schema validation.
4. Deterministic fallback handling.
5. Algorithm selection and execution.
6. Independent result validation.
7. Response generation with a Decision Trace.

**Optional Gemini integration**

AURA uses Google's Gemini API only for structured language extraction.

- Integration through `google-genai`.
- Structured output validated using Pydantic.
- Strict schema enforcement with `extra="forbid"`.
- Rejects malformed or out-of-range model responses.
- Deterministic rule-based and UI form fallbacks.

Gemini does not execute the graph-search, scheduling, puzzle-solving, or probabilistic algorithms.

### 6. Memory & Session Isolation

AURA includes a memory system designed around user control and explicit consent.

- Preference management.
- Consent-based memory storage.
- View and delete controls.
- SQLite-backed persistence.
- Session isolation for public deployment.

Memory-saving operations are protected through application-level permission checks and database constraints, including `CHECK (approved = 1)`.

---

## 🏗️ System Architecture

AURA follows a modular, layered architecture that separates algorithm implementation, AI orchestration, application services, visualization, and user interface.

```mermaid
flowchart TD
    U["User Interface - Streamlit"]
    UI["Home | Chat | Task Planner<br/>AI Playground | Probabilistic | Memory"]
    A["Agent Layer"]
    I["Intent Routing"]
    E["Extraction + Pydantic Validation"]
    O["Orchestrator"]
    ALG["Algorithm Layer"]
    S["Search Algorithms"]
    OPT["Optimization Algorithms"]
    P["Problem Solving"]
    PR["Probabilistic Algorithms"]
    SV["Service Layer"]
    V["Visualization Layer - Plotly"]
    DB[("SQLite Database")]
    G["Optional Gemini API"]
    VAL["Independent Validation"]
    R["Decision Trace + Final Result"]

    U --> UI --> A
    A --> I --> E --> O
    E -. Optional extraction .-> G
    O --> ALG
    ALG --> S
    ALG --> OPT
    ALG --> P
    ALG --> PR
    O --> SV
    SV --> DB
    ALG --> VAL
    VAL --> V
    V --> R
    R --> UI
```

### Project Structure

```text
AURA/
│
├── app.py
├── chatbot.py
├── config.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── pages/
│   ├── 1_Task_Planner.py
│   ├── 2_AI_Playground.py
│   ├── 3_Probabilistic.py
│   └── 4_Memory.py
│
├── src/
│   ├── agent/
│   │   ├── intent.py
│   │   ├── schemas.py
│   │   ├── extraction.py
│   │   ├── orchestrator.py
│   │   └── assistant.py
│   │
│   ├── algorithms/
│   │   ├── search/
│   │   ├── optimization/
│   │   ├── problem_solving/
│   │   └── probabilistic/
│   │
│   ├── services/
│   │   ├── task_service.py
│   │   ├── search_playground_service.py
│   │   ├── puzzle_service.py
│   │   ├── probability_service.py
│   │   ├── memory_service.py
│   │   └── session_service.py
│   │
│   └── visualization/
│       ├── graph_view.py
│       ├── schedule_view.py
│       └── probability_view.py
│
├── scripts/
│   └── run_benchmarks.py
│
├── tests/
│
└── docs/
    ├── BENCHMARKS.md
    └── benchmarks/
        └── latest_results.json
```

### Architectural Design Principles

- **Separation of concerns:** Algorithm implementations are independent of Streamlit and Gemini.
- **Modularity:** Each AI capability is organized into dedicated modules.
- **Reusability:** Services connect UI components to reusable algorithm implementations.
- **Validation-first execution:** Results are checked independently instead of being blindly trusted.
- **Testability:** Automated tests enforce architectural boundaries and algorithmic correctness.

---

## 📊 Performance & Benchmark Results

AURA includes a reproducible benchmarking system implemented in `scripts/run_benchmarks.py`.

The following results are recorded in the project's benchmark reports.

### Intent Classification

\<details> \<summary>\<strong>Held-out evaluation — 114 labelled sentences\</strong>\</summary>

| Metric                |     Result |
| --------------------- | ---------: |
| Correct predictions   |        109 |
| Incorrect predictions |          5 |
| Accuracy              | **95.61%** |
| Evaluation samples    |        114 |

The benchmark also documents misclassified inputs and overlapping intent patterns.

\</details>

### Scheduling Optimization

Evaluation performed across 30 fixed random seeds (`0–29`), with 10 tasks and an 8-hour availability budget.

| Metric             | Hill Climbing | Simulated Annealing |
| ------------------ | ------------: | ------------------: |
| Mean fitness       |       240.375 |         **243.992** |
| Median fitness     |         244.0 |               244.0 |
| Standard deviation |         6.362 |           **0.046** |
| Minimum fitness    |         226.0 |          **243.75** |
| Maximum fitness    |         244.0 |               244.0 |
| Validated runs     |         30/30 |               30/30 |

**Head-to-head results:**

- Simulated Annealing wins: 8
- Hill Climbing wins: 1
- Ties: 21

### Incremental Pathfinding

D\* Lite was evaluated against fresh A\* replanning after increasing the edge cost between Hostel and Cafeteria from 2 to 25 on the campus graph.

| Metric              | D\* Lite | Fresh A\* |
| ------------------- | -------: | --------: |
| Replanned path cost |     10.0 |      10.0 |
| Nodes expanded      |        5 |         5 |

Both algorithms produced matching path costs and expansion counts in this experiment.

**Reproducibility:** Detailed results, evaluation configurations, and documented failure cases are available in:

- `docs/BENCHMARKS.md`
- `docs/benchmarks/latest_results.json`
- `scripts/run_benchmarks.py`

---

## 🛠️ Technology Stack

| Category                  | Technologies                                 |
| ------------------------- | -------------------------------------------- |
| Programming Language      | Python 3.11+                                 |
| Frontend / Application UI | Streamlit                                    |
| Data Visualization        | Plotly                                       |
| Data Validation           | Pydantic                                     |
| AI Language Extraction    | Google Gemini API (`google-genai`), optional |
| Database                  | SQLite                                       |
| Testing                   | Pytest                                       |
| Algorithms                | Classical AI and probabilistic algorithms    |
| Version Control           | Git & GitHub                                 |
| Deployment                | Streamlit Community Cloud                    |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11 or higher.
- Git.
- pip package manager.

A Gemini API key is optional. AURA's core functionality works without one.

### 1. Clone the Repository

```bash
git clone https://github.com/apoorva-shree/AURA.git
cd AURA
```

### 2. Create a Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run Automated Tests

```bash
python -m pytest -v
```

### 5. Run Benchmarks

```bash
python scripts/run_benchmarks.py --check
```

### 6. Launch AURA

```bash
python -m streamlit run app.py
```

The application will be available at:

```text
http://localhost:8501
```

---

## 💡 Try AURA Yourself

Start with these example requests and experiments:

**Task Scheduling**

> I have 4 assignments, 2 exams and 5 hours tomorrow. Make a schedule.

AURA extracts the scheduling requirements, asks for missing information when necessary, optimizes the schedule, and validates the resulting constraints.

**Graph Search**

Experiment with BFS, DFS, A\*, IDS, and D\* Lite on configurable graph problems. Compare explored nodes, paths, and costs.

**Problem Solving**

Explore the 8-Puzzle, solve Towers of Hanoi, and investigate percept-based reasoning in Wumpus World.

**Probabilistic Reasoning**

Experiment with the Alarm Bayesian Network, Gaussian Mixture Model fitting, and Hidden Markov Model inference.

---

## 🔐 Configuration & Deployment

### Optional Gemini Configuration

Create a `.env` file from `.env.example` and configure:

```env
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-2.5-flash
```

Do not commit your `.env` file or expose API credentials publicly.

### Streamlit Community Cloud

AURA can be deployed using Streamlit Community Cloud.

Configure the optional Gemini credentials in Streamlit App Secrets.

For public deployments, enable:

```toml
AURA_DEMO_ISOLATE_SESSIONS = "true"
```

This enables per-browser session isolation so visitors do not share chat history, tasks, preferences, or memories.

---

## ⚖️ Known Limitations

AURA is designed as an educational and experimental classical AI system. Its current scope has the following limitations:

- **Intent classification:** Uses deterministic keyword and regex-based routing, with 95.61% accuracy on the current held-out dataset. Unseen phrasing and overlapping keywords can cause misclassification.
- **Task scheduling:** Supports single-day, non-preemptive scheduling with a maximum 24-hour availability window. It does not currently support task-precedence DAGs.
- **Optimization:** Simulated Annealing is heuristic-based and does not guarantee a globally optimal solution.
- **8-Puzzle:** A\* implementation targets standard 3×3 puzzle configurations.
- **Bayesian Networks:** Exact enumeration has exponential complexity with the number of variables and is intended for small-to-medium networks.
- **Gaussian Mixture Models:** Currently supports univariate Gaussian mixtures and may converge to local likelihood optima.
- **Gemini dependency:** Gemini-based extraction requires an API key and available API quota. Deterministic fallbacks remain available.

---

## 🔮 Future Scope

Potential directions for extending AURA include:

- More advanced natural-language intent understanding.
- Additional classical and heuristic optimization algorithms.
- Multi-day and dependency-aware scheduling.
- Larger probabilistic graphical models and approximate inference.
- More comprehensive algorithm comparison and performance visualization.
- Expanded automated evaluation datasets.
- Voice-based interaction.
- Additional integrations and personalized assistant capabilities.

---

## 🎓 Project Motivation

AURA was developed to explore how classical Artificial Intelligence algorithms can be integrated into a practical, explainable, and interactive assistant.

The project focuses on moving beyond simply producing answers and demonstrating the actual computational process behind intelligent decisions.

It brings together concepts from:

- Artificial Intelligence
- Search Algorithms
- Heuristic Optimization
- Constraint Satisfaction
- Probabilistic Reasoning
- Natural Language Processing
- Software Architecture
- Algorithm Validation and Testing

**AURA demonstrates that intelligent systems can be interactive, explainable, measurable, and algorithmically grounded.**

---

## 👩‍💻 Author

**Apoorva Shree**

B.Tech Student | AI & Machine Learning | Software Development

**GitHub:** [https://github.com/apoorva-shree](https://github.com/apoorva-shree)

---

\<p align="center">

**AURA — Ask Anything. Understand Everything.**

*Built with Python, Classical AI, and a focus on explainable intelligence.*

\</p>

