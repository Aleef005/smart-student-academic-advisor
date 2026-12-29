"""About Project page summarizing AI concepts and architecture."""

from __future__ import annotations

import streamlit as st

from modules.ui_helpers import render_hero, render_pills


def render() -> None:
    render_hero(
        "About Smart Student Academic Advisor",
        "An academic laboratory expert system demonstrating genuine symbolic Artificial Intelligence — "
        "knowledge representation, multi-hop logical inference, conflict resolution, and transparent explanation.",
        badge="Module • Documentation & Architecture",
    )

    st.markdown('<div class="section-title">AI Concepts Implemented</div>', unsafe_allow_html=True)
    concepts = [
        ("Knowledge Representation", "Facts, predicate triples, semantic networks, and First-Order Logic axioms."),
        ("Production Rules (IF-THEN)", "40+ modular multi-hop rules persisted inside SQLite with priority & specificity."),
        ("Forward Chaining", "Data-driven fixpoint loop with variable unification and conflict resolution."),
        ("Backward Chaining", "Goal-driven recursive AND/OR proof tree search with cycle detection."),
        ("Semantic Networks & Knowledge Graph", "Directed labeled graph visualized interactively with NetworkX and Plotly."),
        ("Explanation-Based Reasoning", "Full HOW & WHY reasoning trace detailing base facts, rules, and skill gaps."),
    ]
    cols = st.columns(2)
    for idx, (title, desc) in enumerate(concepts):
        with cols[idx % 2]:
            st.markdown(
                f"""
                <div class="info-card">
                    <h4>{title}</h4>
                    <p>{desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-title">Modular System Architecture</div>', unsafe_allow_html=True)
    st.code(
        """
Smart_Student_Advisor/
├── app.py                     # Main Streamlit entry point & sidebar navigation
├── core/
│   ├── knowledge_representation.py  # Fact, SemanticEdge, FOL, KnowledgeBase, Unification
│   ├── rule_engine.py               # Condition, Rule, Matching, Conflict Resolution
│   ├── inference_engine.py          # Forward Chaining, Backward Chaining, Skill Gaps
│   └── explanation_engine.py        # HOW/WHY Explanation & Proof Tree formatters
├── database/
│   ├── schema.sql                   # 10 relational SQLite tables with FK constraints
│   └── db_manager.py                # CRUD manager & automatic JSON seeding
├── data/
│   └── initial_knowledge.json       # Seed facts, 40 rules, FOL axioms, catalog, demos
├── modules/                         # 10 interactive Streamlit UI pages
├── tests/                           # Automated pytest/unittest inference test suites
└── docs/                            # Project report, Mermaid diagrams, test cases
        """.strip(),
        language="text",
    )

    st.markdown('<div class="section-title">Technology Stack</div>', unsafe_allow_html=True)
    st.markdown(
        render_pills(["Python 3", "Streamlit", "SQLite", "NetworkX", "Plotly", "Matplotlib", "Pandas", "pytest"], "blue"),
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="disclaimer-box">
            <b>Academic Integrity Note:</b> Zero machine learning models or hardcoded questionnaire
            if-else trees are used to produce final recommendations. Every specialization, career path,
            programming language, and academic subject recommendation is derived dynamically by the
            symbolic Inference Engine operating on editable SQLite Knowledge Base rules.
        </div>
        """,
        unsafe_allow_html=True,
    )
