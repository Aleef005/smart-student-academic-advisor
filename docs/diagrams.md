# System Diagrams — Smart Student Academic Advisor

## 1. System Architecture Diagram

```mermaid
flowchart TB
    UI["Streamlit Frontend (modules/*.py + assets/style.css)"]
    APP["app.py (Navigation & Session Controller)"]
    CORE_KR["core/knowledge_representation.py<br/>(Fact, SemanticEdge, FOL, KnowledgeBase)"]
    CORE_RE["core/rule_engine.py<br/>(Condition, Rule, Matching, Conflict Resolution)"]
    CORE_IE["core/inference_engine.py<br/>(Forward Chaining, Backward Chaining, Skill Gaps)"]
    CORE_EX["core/explanation_engine.py<br/>(HOW/WHY Traces & Proof Trees)"]
    DB["database/db_manager.py<br/>(SQLite CRUD + Seeding)"]
    SQLITE[("SQLite database/advisor.db")]
    JSON["data/initial_knowledge.json"]

    APP --> UI
    UI --> DB
    UI --> CORE_IE
    UI --> CORE_EX
    CORE_IE --> CORE_RE
    CORE_IE --> CORE_KR
    CORE_EX --> CORE_IE
    DB --> CORE_KR
    DB --> CORE_RE
    DB <--> SQLITE
    JSON -. "auto-seed / reset" .-> DB
```

---

## 2. Database ER Diagram

```mermaid
erDiagram
    Students ||--o{ Student_Skills : has
    Students ||--o{ Student_Interests : prefers
    Students ||--o{ Recommendations : receives
    Students ||--o{ Reasoning_History : runs
    Production_Rules ||--|{ Rule_Conditions : requires

    Students {
        int student_id PK
        text student_code UK
        text name
        text department
        text academic_year
        real cgpa
    }
    Student_Skills {
        int skill_id PK
        int student_id FK
        text skill_name
        text proficiency_level
    }
    Student_Interests {
        int interest_id PK
        int student_id FK
        text interest_name
    }
    Knowledge_Facts {
        int fact_id PK
        text predicate
        text subject
        text object
        text category
    }
    Production_Rules {
        text rule_id PK
        text name
        text conclusion_predicate
        text conclusion_subject
        text conclusion_object
        int priority
        text category
        int enabled
    }
    Rule_Conditions {
        int condition_id PK
        text rule_id FK
        text predicate
        text subject
        text object
        int negated
        text label
    }
    Recommendations {
        int recommendation_id PK
        int student_id FK
        text student_label
        text recommendation_type
        text recommended_item
        real compatibility_score
    }
    Reasoning_History {
        int history_id PK
        int student_id FK
        text algorithm
        text goal
        text result
        int rules_fired_count
        int derived_facts_count
    }
```

---

## 3. Knowledge Representation Diagram (Semantic Network Slice)

```mermaid
flowchart LR
    PY["Python<br/>(Language)"] -->|Used_For| ML["Machine Learning<br/>(Subject)"]
    STAT["Statistics<br/>(Skill)"] -->|Requires| ML
    MATH["Mathematics<br/>(Skill)"] -->|Related_To| AIML["AI & ML<br/>(Specialization)"]
    ML -->|Belongs_To| AIML
    AIML -->|Career_Path| AIE["AI Engineer<br/>(Career)"]
    AIML -->|Career_Path| RES["Researcher<br/>(Career)"]
    JS["JavaScript<br/>(Language)"] -->|Used_For| WEB["Web Development<br/>(Specialization)"]
    WEB -->|Career_Path| WDEV["Web Developer<br/>(Career)"]
    SQL["SQL<br/>(Language)"] -->|Used_For| DS["Data Science<br/>(Specialization)"]
    DS -->|Career_Path| DSCI["Data Scientist<br/>(Career)"]
```

---

## 4. Forward Chaining Algorithm Flowchart

```mermaid
flowchart TD
    S["Start: Load Domain Facts + Student Facts into Working Memory"]
    M["Match All Enabled Production Rules Against Working Memory"]
    F["Filter Out Duplicate / Already-Derived Conclusions"]
    C{"Conflict Set Empty?"}
    R["Apply Conflict Resolution<br/>(Priority -> Specificity -> Rule ID)"]
    A["Assert Winning Conclusion into Working Memory & Log Step"]
    E["Stop (Fixpoint Reached): Return Derived Facts & Full Trace"]

    S --> M --> F --> C
    C -- No --> R --> A --> M
    C -- Yes --> E
```

---

## 5. Backward Chaining Algorithm Flowchart

```mermaid
flowchart TD
    S["Start: prove(Goal, Visited)"]
    CYC{"Goal in Visited?"}
    RET_C["Return FALSE (CYCLE detected)"]
    KNOWN{"Goal Exists in Knowledge Base?"}
    RET_T["Return TRUE (Direct FACT)"]
    FIND["Find Rules Whose Conclusion Unifies with Goal"]
    ANY{"Any Matching Rule?"}
    RET_N["Return FALSE (Missing Fact)"]
    LOOP["Sort Rules by Priority & Specificity; Pick Next Rule"]
    SUB["Recursively prove() Every Rule Condition Sub-Goal"]
    ALL{"All Conditions Proven?"}
    RET_RP["Return TRUE (RULE_PROVEN + Proof Tree)"]
    MORE{"More Matching Rules?"}
    RET_F["Return FALSE (Best Partial Failed Node)"]

    S --> CYC
    CYC -- Yes --> RET_C
    CYC -- No --> KNOWN
    KNOWN -- Yes --> RET_T
    KNOWN -- No --> FIND --> ANY
    ANY -- No --> RET_N
    ANY -- Yes --> LOOP --> SUB --> ALL
    ALL -- Yes --> RET_RP
    ALL -- No --> MORE
    MORE -- Yes --> LOOP
    MORE -- No --> RET_F
```
