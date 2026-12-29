# Smart Student Academic Advisor
### An Intelligent Knowledge-Based Expert System

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://smart-student-academic-advisor-nytg7zorggue2vxlznsizn.streamlit.app/)

**Live Demo:** https://smart-student-academic-advisor-nytg7zorggue2vxlznsizn.streamlit.app/

An interactive, modular Artificial Intelligence web application that advises students on **academic specializations**, **programming languages**, **subjects**, **career paths**, and **prerequisite skill gaps** using genuine symbolic reasoning — **zero machine learning** and **zero hardcoded questionnaire mappings**.

---

## Key AI Concepts Demonstrated

- **Knowledge Representation** (Fact-Based Predicates, Production Rules, Semantic Networks, First-Order Logic)
- **Knowledge Base & Working Memory** (SQLite-backed, dynamically editable)
- **Production Rules (`IF–THEN`)** (40 multi-hop rules across 4 layers: Foundation → Specialization → Career → Language/Subject)
- **Forward Chaining** (Data-driven fixpoint loop with variable unification)
- **Backward Chaining** (Goal-driven recursive AND/OR proof tree with cycle detection)
- **Conflict Resolution** (Priority + Specificity, Specificity First, Rule Order)
- **Semantic Networks & Interactive Knowledge Graph** (NetworkX + Plotly)
- **Explanation-Based Reasoning** (Complete **HOW** & **WHY** reasoning trace)
- **Skill Gap Analysis** (Derived against KB `Requires` predicates + catalog prerequisites)

---

## Problem Statement & Objectives

University students often struggle to align their programming skills, foundational coursework, interests, and career goals with an appropriate specialization. Simple static forms or black-box ML predictors lack logical transparency.

**Objectives:**
1. Represent academic domain knowledge formally using predicate facts, IF-THEN production rules, semantic triples, and First-Order Logic axioms.
2. Implement true Forward Chaining and Backward Chaining inference algorithms in Python.
3. Provide complete, auditable explanations for every recommendation and proof outcome.
4. Enable live Knowledge Base administration so updates immediately affect future reasoning.
5. Visualize relationships across languages, subjects, skills, specializations, and careers in an interactive Knowledge Graph.

---

## Technology Stack

| Layer | Technologies |
|-------|-------------|
| AI / Backend | Python 3, custom symbolic `InferenceEngine`, `RuleEngine`, `ExplanationEngine` |
| Frontend | Streamlit, custom CSS (`assets/style.css`), semantic HTML & SVG branding |
| Knowledge & Graph | Python dataclasses/dicts, NetworkX |
| Visualization | Plotly, Matplotlib |
| Persistence | SQLite (`PRAGMA foreign_keys = ON`) |
| Testing | `unittest` / `pytest` |

---

## Project Structure

```text
Smart_Student_Advisor/
├── app.py                        # Entry point & sidebar navigation
├── requirements.txt
├── README.md
├── assets/
│   └── style.css                 # Academic technology theme
├── core/
│   ├── knowledge_representation.py
│   ├── rule_engine.py
│   ├── inference_engine.py
│   └── explanation_engine.py
├── database/
│   ├── schema.sql                # Relational SQLite schema (10 tables)
│   └── db_manager.py             # Thread-safe CRUD & automatic JSON seeding
├── data/
│   └── initial_knowledge.json    # 71 domain facts, 40 rules, 8 FOL axioms, catalog, 3 demos
├── modules/
│   ├── ui_helpers.py
│   ├── dashboard.py
│   ├── student_profile.py
│   ├── recommendation.py
│   ├── knowledge_base.py
│   ├── knowledge_graph.py
│   ├── forward_chaining.py
│   ├── backward_chaining.py
│   ├── reasoning_simulator.py
│   ├── admin_panel.py
│   └── about.py
├── tests/
│   ├── test_forward_chaining.py
│   └── test_backward_chaining.py
└── docs/
    ├── project_report.md
    ├── diagrams.md
    └── test_cases.md
```

---

## Installation & Running

1. **Navigate to the project folder:**
   ```bash
   cd Smart_Student_Advisor
   ```
2. **Create and activate a virtual environment (recommended):**
   ```bash
   python -m venv .venv
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the automated unit tests:**
   ```bash
   pytest -v
   ```
   *(Or using Python's built-in unittest: `python -m unittest discover -s tests -v`)*
5. **Launch the Streamlit web application:**
   ```bash
   streamlit run app.py
   ```
   The SQLite database (`database/advisor.db`) is created and automatically seeded from `data/initial_knowledge.json` on first launch.

---

## Sample Input & Output

### Input (Student Facts)
```prolog
Student_Knows(Student1, Python)
Student_Tech(Student1, Statistics)
Student_Tech(Student1, Mathematics)
Student_Interested(Student1, Artificial_Intelligence)
```

### Forward Chaining Reasoning Trace
```text
Step 1 [R01 — Quantitative Python Foundation]
  Derived: Foundation_Ready(Student1, Quantitative_Python)
Step 2 [R09 — AI & ML Track (AI Interest + Quantitative Python)]
  Derived: Recommend_Specialization(Student1, Artificial_Intelligence_and_ML)
Step 3 [R12 — Data Science Track (Core Quantitative)]
  Derived: Recommend_Specialization(Student1, Data_Science)
Step 4 [R26 — Career: AI Engineer]
  Derived: Recommend_Career(Student1, AI_Engineer)
Step 5 [R34 — Language Rec: Python for AI/DS]
  Derived: Recommend_Language(Student1, Python)
```

### Backward Chaining Query
- **Goal:** `Recommend_Specialization(Student1, Artificial_Intelligence_and_ML)`
- **Verdict:** `TRUE`
- **Rules Satisfied:** `R01`, `R09`

---

## Further Documentation
- [Full Project Report](docs/project_report.md)
- [Architecture, ER & Algorithm Diagrams](docs/diagrams.md)
- [Sample Test Cases & Verification Matrix](docs/test_cases.md)
