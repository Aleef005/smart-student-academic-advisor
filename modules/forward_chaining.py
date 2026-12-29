"""Module 5A: Dedicated Forward Chaining Visualizer."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from core.inference_engine import InferenceEngine
from core.knowledge_representation import humanize
from database.db_manager import DatabaseManager
from modules.ui_helpers import format_student_facts_summary, get_active_student_and_kb, render_hero, render_pills


def render(db: DatabaseManager) -> None:
    render_hero(
        "Forward Chaining (Data-Driven Inference)",
        "Starts from known student and domain facts, iteratively matches IF-THEN production rules, "
        "resolves conflicts via Priority & Specificity, asserts new intermediate and final conclusions "
        "into Working Memory, and halts at a logical fixpoint.",
        badge="Module 5A • Data-Driven Reasoning",
    )

    profile, kb = get_active_student_and_kb(db, include_domain_facts=True)
    rules = db.load_rules(enabled_only=True)

    c1, c2 = st.columns([2.2, 1])
    c1.info(f"**Active Student:** {format_student_facts_summary(profile)}")
    strategy = c2.selectbox(
        "Conflict Resolution",
        ["Priority + Specificity", "Specificity First", "Rule Order"],
    )

    run_btn = st.button("⚡ Execute Forward Chaining", type="primary")
    engine = InferenceEngine(rules)
    result = engine.forward_chain(kb, conflict_strategy=strategy)

    if run_btn:
        db.log_reasoning_run(
            student_id=profile.get("student_id"),
            student_label=profile.get("name") or "Student1",
            algorithm="Forward Chaining",
            goal="All reachable conclusions",
            result=f"Derived {len(result.derived_facts)} fact(s)",
            rules_fired_count=len(result.triggered_rule_ids),
            derived_facts_count=len(result.derived_facts),
            trace_payload={"rules": result.triggered_rule_ids, "strategy": strategy},
        )
        st.success(f"Executed & logged to Reasoning History! {result.halted_reason}")

    # KPI Row
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Initial Facts", len(result.initial_facts))
    m2.metric("Reasoning Steps", len(result.steps))
    m3.metric("Newly Derived Facts", len(result.derived_facts))
    m4.metric("Final Working Memory", len(result.final_kb))

    if not result.steps:
        st.warning("No production rules were satisfied by the current student facts. Add skills/interests in Student Profile or try the Reasoning Simulator.")
        return

    # Working Memory Growth Chart
    wm_df = pd.DataFrame(
        [
            {"Step": 0, "Working Memory Size": len(result.initial_facts), "Derived": "Initial State"}
        ]
        + [
            {
                "Step": s.step_number,
                "Working Memory Size": s.working_memory_size,
                "Derived": f"{s.selected_rule_id}: {humanize(s.derived_fact.object)}",
            }
            for s in result.steps
        ]
    )
    fig = px.line(
        wm_df,
        x="Step",
        y="Working Memory Size",
        markers=True,
        hover_data=["Derived"],
        title="Working Memory Growth Across Forward Chaining Steps",
    )
    fig.update_traces(line_color="#2563EB", line_width=3, marker_size=9)
    fig.update_layout(height=280, plot_bgcolor="white", paper_bgcolor="white", margin=dict(l=10, r=10, t=40, b=10))
    st.plotly_chart(fig, width="stretch")

    # Step-by-step Trace
    st.markdown('<div class="section-title">Step-by-Step Inference Trace</div>', unsafe_allow_html=True)
    for step in result.steps:
        matched_html = render_pills([mf.to_logic_str() for mf in step.matched_facts], "blue")
        conflict_html = render_pills(step.conflict_set_ids, "amber")
        st.markdown(
            f"""
            <div class="trace-step proven">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                    <b>Step {step.step_number} — Rule Fired: <code>{step.selected_rule_id}</code> ({step.selected_rule_name})</b>
                    <span class="pill pill-green">Priority {step.rule_priority} | Conds {step.rule_specificity}</span>
                </div>
                <div style="margin:0.35rem 0; font-size:0.84rem;">
                    <b>Conflict Set Candidates:</b> {conflict_html}<br/>
                    <b>Conflict Resolution:</b> {step.resolution_reason}<br/>
                    <b>Matched Facts:</b> {matched_html}<br/>
                    <b>Newly Derived Fact:</b> <span class="pill pill-teal">{step.derived_fact.to_logic_str()}</span>
                </div>
                <div style="font-size:0.82rem; color:#475569;"><i>{step.explanation}</i></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Summary of Derived Facts
    st.markdown('<div class="section-title">All Newly Derived Facts</div>', unsafe_allow_html=True)
    derived_df = pd.DataFrame(
        [
            {
                "Rule": f.derived_by,
                "Predicate Form": f.to_logic_str(),
                "Human Readable": f.to_readable(),
                "Category": f.category,
            }
            for f in result.derived_facts
        ]
    )
    st.dataframe(derived_df, width="stretch", hide_index=True)
