"""Module 1: Dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from core.knowledge_representation import humanize
from database.db_manager import DatabaseManager
from modules.ui_helpers import format_student_facts_summary, get_active_student_and_kb, navigate_to, render_hero


def render(db: DatabaseManager) -> None:
    render_hero(
        "Smart Student Academic Advisor",
        "An Intelligent Knowledge-Based Expert System powered by structured Knowledge Representation, "
        "IF-THEN Production Rules, Forward & Backward Chaining, First-Order Logic, Semantic Networks, "
        "and transparent Explanation-Based Reasoning.",
        badge="AI Expert System • Rule-Based Inference",
    )

    stats = db.get_dashboard_stats()
    active_profile, _ = get_active_student_and_kb(db, include_domain_facts=False)

    # Active student strip
    st.info(f"**Active Student Profile:** {format_student_facts_summary(active_profile)}")

    # KPI Row
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Knowledge Facts</div>
                <div class="kpi-value">{stats['total_facts']}</div>
                <div class="kpi-sub">Structured semantic & domain triples</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f"""
            <div class="kpi-card teal">
                <div class="kpi-label">Inference Rules</div>
                <div class="kpi-value">{stats['total_rules']}</div>
                <div class="kpi-sub">{stats['enabled_rules']} active IF-THEN production rules</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f"""
            <div class="kpi-card emerald">
                <div class="kpi-label">Specializations</div>
                <div class="kpi-value">{stats['specializations']}</div>
                <div class="kpi-sub">Academic tracks in catalog</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            f"""
            <div class="kpi-card amber">
                <div class="kpi-label">Career Paths</div>
                <div class="kpi-value">{stats['careers']}</div>
                <div class="kpi-sub">{stats['fol_count']} First-Order Logic axioms</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-title">How This Knowledge-Based System Works</div>', unsafe_allow_html=True)
    steps = [
        ("1", "Student Facts", "Profile converts into symbolic predicates like Student_Knows(Student1, Python)."),
        ("2", "Knowledge Base", "Stores domain triples, semantic links, prerequisites, and FOL axioms in SQLite."),
        ("3", "Production Rules", "40+ multi-hop IF-THEN rules across foundations, specializations, and careers."),
        ("4", "Inference Engine", "Forward Chaining derives conclusions; Backward Chaining proves goals."),
        ("5", "Explanation Facility", "Traces every rule, matched fact, conflict winner, and skill gap transparently."),
    ]
    p_cols = st.columns(len(steps))
    for col, (num, title, desc) in zip(p_cols, steps):
        with col:
            st.markdown(
                f"""
                <div class="pipeline-step">
                    <div class="pipeline-num">{num}</div>
                    <div class="pipeline-title">{title}</div>
                    <div class="pipeline-desc">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-title">Quick Navigation</div>', unsafe_allow_html=True)
    q1, q2, q3, q4, q5 = st.columns(5)
    with q1:
        if st.button("👤 Student Profile", width="stretch"):
            navigate_to("Student Profile")
    with q2:
        if st.button("🎯 Recommendations", width="stretch"):
            navigate_to("Get Recommendations")
    with q3:
        if st.button("🕸️ Knowledge Graph", width="stretch"):
            navigate_to("Knowledge Graph")
    with q4:
        if st.button("⚡ Forward Chaining", width="stretch"):
            navigate_to("Forward Chaining")
    with q5:
        if st.button("🧪 Reasoning Simulator", width="stretch"):
            navigate_to("Reasoning Simulator")

    # Charts & Recent Activity
    left, right = st.columns([1.05, 1.15])
    with left:
        st.markdown('<div class="section-title">Knowledge Base Composition</div>', unsafe_allow_html=True)
        rules = db.list_rule_dicts()
        if rules:
            df_rules = pd.DataFrame(rules)
            cat_counts = df_rules["category"].value_counts().reset_index()
            cat_counts.columns = ["Rule Category", "Count"]
            fig = px.bar(
                cat_counts,
                x="Rule Category",
                y="Count",
                color="Rule Category",
                text="Count",
                color_discrete_sequence=["#2563EB", "#0D9488", "#059669", "#D97706", "#7C3AED"],
            )
            fig.update_layout(
                height=310,
                showlegend=False,
                margin=dict(l=10, r=10, t=20, b=10),
                plot_bgcolor="white",
                paper_bgcolor="white",
                xaxis_title="",
                yaxis_title="Production Rules",
            )
            fig.update_traces(textposition="outside")
            st.plotly_chart(fig, width="stretch")

    with right:
        st.markdown('<div class="section-title">Recent Recommendation Activities</div>', unsafe_allow_html=True)
        recent = db.get_recent_recommendations(limit=8)
        if recent:
            rows = [
                {
                    "Student": r["student_label"],
                    "Type": r["recommendation_type"],
                    "Recommendation": humanize(r["recommended_item"]),
                    "Score": f"{r['compatibility_score']:.0f}%",
                    "Rules": ", ".join(r["triggered_rules"]),
                }
                for r in recent
            ]
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.markdown(
                """
                <div class="info-card">
                    <h4>No Recommendation Runs Yet</h4>
                    <p>Open <b>Student Profile</b> to submit or load a demo student, then run
                    <b>Get Recommendations</b> to populate live inference history.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        history = db.get_reasoning_history(limit=5)
        if history:
            st.caption("Latest Inference Engine Executions")
            h_df = pd.DataFrame(
                [
                    {
                        "Algorithm": h["algorithm"],
                        "Student": h["student_label"],
                        "Result": h["result"],
                        "Rules Fired": h["rules_fired_count"],
                    }
                    for h in history
                ]
            )
            st.dataframe(h_df, width="stretch", hide_index=True)
