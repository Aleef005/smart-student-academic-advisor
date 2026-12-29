# Project Report: Smart Student Academic Advisor

## 1. Introduction
**Smart Student Academic Advisor** is a Knowledge-Based Expert System designed to guide computer science and engineering students in choosing academic specializations, programming languages, elective courses, and career paths. Unlike statistical classifiers or hardcoded form logic, every decision is derived via formal symbolic inference over an editable Knowledge Base.

## 2. Problem Statement
Students entering upper-division coursework frequently lack clarity on how their existing languages, technical fundamentals, and interests connect to specializations and industry roles. Traditional static quizzes provide opaque outputs without explaining *why* a path was chosen or *what* prerequisites are missing.

## 3. Objectives
- Model academic advising expertise with formal **Knowledge Representation** techniques.
- Implement working **Forward Chaining** and **Backward Chaining** algorithms from scratch in Python.
- Enforce **Conflict Resolution** (Priority, Specificity, Rule Order) to prevent contradictory or duplicate recommendations.
- Provide an auditable **Explanation Facility** showing facts, rules, and derivation chains.
- Deliver an interactive **Knowledge Graph** and **Reasoning Simulator** ideal for laboratory demonstrations.
- Persist all facts, rules, student profiles, and history in **SQLite** with full CRUD administration.

## 4. Knowledge Representation Techniques
1. **Fact-Based Representation**: Ground triples stored as `Predicate(Subject, Object)` (e.g., `Student_Knows(Student1, Python)`, `Requires(Machine_Learning, Python)`).
2. **Production Rules (`IF–THEN`)**: 40 structured rules organized into four inference tiers:
   - *Layer 1 (Foundation)*: `R01`–`R08` synthesize intermediate readiness facts (`Foundation_Ready`).
   - *Layer 2 (Specialization)*: `R09`–`R25` infer suitable academic tracks.
   - *Layer 3 (Career)*: `R26`–`R33` chain from derived specializations to careers.
   - *Layer 4 (Language & Subject)*: `R34`–`R40` recommend languages and core courses.
3. **Semantic Networks**: Directed labeled relationships (`Used_For`, `Requires`, `Belongs_To`, `Career_Path`, `Related_To`) rendered interactively using NetworkX and Plotly.
4. **First-Order Logic (FOL)**: 8 formal axioms demonstrating universal (`∀`), existential (`∃`), conjunction (`∧`), negation (`¬`), and implication (`→`).

## 5. Inference Engine Design
- **Variable Unification**: Supports pattern variables (e.g., `?s`) allowing one general rule to apply to any student instance.
- **Forward Chaining (Data-Driven)**: Copies initial facts into Working Memory, iteratively matches enabled rules, builds the Conflict Set, selects the highest-ranked activation via Conflict Resolution, asserts novel conclusions, and halts at a fixpoint.
- **Backward Chaining (Goal-Driven)**: Recursively searches for rules whose conclusion unifies with a target goal, decomposes into sub-goals, tracks visited nodes to prevent infinite cycles, and returns a full AND/OR Proof Tree (`TRUE` / `FALSE`).
- **Rule-Based Compatibility Scoring**: Transparently computes `matched_conditions / total_conditions × 100%` for partial-match guidance — explicitly labeled as a deterministic compatibility score rather than a statistical probability.

## 6. Database Structure
Managed by `database/db_manager.py` with `PRAGMA foreign_keys = ON`:
- `Students`, `Student_Skills`, `Student_Interests`
- `Knowledge_Facts`, `Production_Rules`, `Rule_Conditions`
- `Recommendations`, `Reasoning_History`
- `Academic_Catalog`, `FOL_Statements`

## 7. Limitations
- Uses deterministic Boolean matching (binary fact presence) rather than fuzzy proficiency weighting or certainty factors.
- Closed-world assumption treats omitted facts as unknown/false.
- Single-student working memory symbol (`Student1`) is used per interactive evaluation session (though multiple student profiles are persisted in SQLite).
- Streamlit node inspection uses a dedicated concept selector alongside graph hover/zoom/pan rather than custom JavaScript click callbacks for cross-version reliability.

## 8. Future Improvements
- Add **Certainty Factors (CF)** / fuzzy membership degrees for `Beginner` vs `Intermediate` vs `Advanced` skills.
- Support **Dynamic `WHY` Q&A Dialogues** where Backward Chaining interactively prompts the student only for missing facts.
- Import/export Knowledge Base packs as JSON/OWL/RDF ontologies.
- Integrate prerequisite DAG course-scheduling across semesters using topological sorting.
