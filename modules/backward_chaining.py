"""Module 5B: Dedicated Backward Chaining Goal Verifier."""

from __future__ import annotations

import streamlit as st

from core.explanation_engine import format_proof_tree_text, summarize_backward_result
from core.inference_engine import InferenceEngine, ProofNode
from core.knowledge_representation import Fact, humanize
from database.db_manager import DatabaseManager
from modules.ui_helpers import format_student_facts_summary, get_active_student_and_kb, render_hero, render_pills


def _render_proof_node(node: ProofNode) -> None:
    """Recursively render an AND/OR proof tree node with crisp colored cards."""
    margin = node.depth * 24
    cls = "proven" if node.proven else "failed"
    badge = (
        '<span class="pill pill-green">✓ PROVEN</span>'
        if node.proven
        else '<span class="pill pill-rose">✗ FAILED</span>'
    )
    if node.status == "FACT":
        title = f"Known Fact: <code>{node.goal.to_logic_str()}</code>"
    elif node.status == "RULE_PROVEN":
        title = f"Rule <code>{node.rule_id}</code> ({node.rule_name}) → <code>{node.goal.to_logic_str()}</code>"
    elif node.status == "RULE_FAILED":
        title = f"Rule <code>{node.rule_id}</code> ({node.rule_name}) incomplete for <code>{node.goal.to_logic_str()}</code>"
    elif node.status == "CYCLE":
        title = f"Cycle Detected: <code>{node.goal.to_logic_str()}</code>"
    else:
        title = f"Missing Fact: <code>{node.goal.to_logic_str()}</code>"

    st.markdown(
        f"""
        <div class="trace-step {cls}" style="margin-left:{margin}px;">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
                <span style="font-size:0.88rem;">{title}</span>
                {badge}
            </div>
            <div style="font-size:0.8rem; color:#475569; margin-top:0.2rem;">{node.message}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    for child in node.children:
        _render_proof_node(child)


def render(db: DatabaseManager) -> None:
    render_hero(
        "Backward Chaining (Goal-Driven Verification)",
        "Select a hypothesis such as 'Is Artificial Intelligence and Machine Learning suitable?'. "
        "The engine recursively searches rules whose conclusion matches the goal and verifies every "
        "supporting sub-goal down to base student facts.",
        badge="Module 5B • Goal-Driven Reasoning",
    )

    profile, kb = get_active_student_and_kb(db, include_domain_facts=True)
    rules = db.load_rules(enabled_only=True)
    catalog_map = db.get_catalog_map()

    st.info(f"**Active Student:** {format_student_facts_summary(profile)}")

    # Build goal choices dynamically from loaded production rules!
    goal_map = {}
    for r in rules:
        if r.conclusion.predicate in (
            "Recommend_Specialization",
            "Recommend_Career",
            "Foundation_Ready",
            "Recommend_Language",
            "Recommend_Subject",
        ):
            name = catalog_map.get(r.conclusion.object, {}).get("name", humanize(r.conclusion.object))
            if r.conclusion.predicate == "Recommend_Specialization":
                question = f"Is {name} a suitable specialization?"
            elif r.conclusion.predicate == "Recommend_Career":
                question = f"Is {name} a suitable career path?"
            elif r.conclusion.predicate == "Foundation_Ready":
                question = f"Has the student achieved the {name} foundation?"
            elif r.conclusion.predicate == "Recommend_Language":
                question = f"Should {name} be recommended as a programming language?"
            else:
                question = f"Should {name} be recommended as an academic subject?"
            goal_map[question] = (r.conclusion.predicate, "Student1", r.conclusion.object)

    if not goal_map:
        st.warning("No goal rules found in the Knowledge Base.")
        return

    gc1, gc2 = st.columns([2.4, 1])
    selected_q = gc1.selectbox("Select Goal Hypothesis to Verify:", sorted(goal_map.keys()))
    pred, subj, obj = goal_map[selected_q]
    goal_fact = Fact(predicate=pred, subject=subj, object=obj, source="goal")

    run_btn = gc2.button("🔍 Verify Goal (Backward Chain)", type="primary", width="stretch")

    engine = InferenceEngine(rules)
    bw = engine.backward_chain(goal_fact, kb)

    if run_btn:
        db.log_reasoning_run(
            student_id=profile.get("student_id"),
            student_label=profile.get("name") or "Student1",
            algorithm="Backward Chaining",
            goal=goal_fact.to_logic_str(),
            result="TRUE" if bw.proven else "FALSE",
            rules_fired_count=len(bw.rules_used),
            derived_facts_count=1 if bw.proven else 0,
            trace_payload={"rules_used": bw.rules_used, "proven": bw.proven},
        )

    # Verdict Banner
    if bw.proven:
        st.markdown(
            f"""
            <div class="rec-card verified">
                <h3 style="margin:0; color:#047857;">✅ TRUE — Goal Established!</h3>
                <p style="margin:0.35rem 0 0 0; color:#065F46;">
                    <b>Goal:</b> <code>{goal_fact.to_logic_str()}</code><br/>
                    All required sub-goals and prerequisite facts were verified via recursive backward chaining.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""
            <div class="rec-card" style="border-left-color:#E11D48; background:#FFF1F2;">
                <h3 style="margin:0; color:#BE123C;">❌ FALSE — Goal Not Established</h3>
                <p style="margin:0.35rem 0 0 0; color:#881337;">
                    <b>Goal:</b> <code>{goal_fact.to_logic_str()}</code><br/>
                    One or more prerequisite facts or supporting sub-goals are missing from the current student profile.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    sc1, sc2 = st.columns(2)
    with sc1:
        st.markdown(
            f"""
            <div class="info-card">
                <h4>Verified Supporting Facts ({len(bw.supporting_facts)})</h4>
                {render_pills([f.to_readable() for f in bw.supporting_facts], 'green')}
            </div>
            """,
            unsafe_allow_html=True,
        )
    with sc2:
        st.markdown(
            f"""
            <div class="info-card">
                <h4>Missing Required Facts ({len(bw.missing_facts)})</h4>
                {render_pills([f.to_readable() for f in bw.missing_facts], 'rose')}
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-title">Visual Recursive Proof Tree</div>', unsafe_allow_html=True)
    _render_proof_node(bw.proof_tree)

    with st.expander("📋 Raw Recursive Search Trace & Formal Proof Summary"):
        st.code(summarize_backward_result(bw), language="text")
        st.caption("Step-by-step recursion log:")
        st.code("\n".join(bw.steps_log), language="text")
