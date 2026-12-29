"""Module 9: Interactive AI Reasoning Simulator (Lab Presentation Workbench)."""

from __future__ import annotations

import streamlit as st

from core.explanation_engine import format_proof_tree_text
from core.inference_engine import InferenceEngine
from core.knowledge_representation import Fact, KnowledgeBase, humanize
from database.db_manager import DatabaseManager
from modules.ui_helpers import render_hero, render_pills


PRESET_FACTS = [
    ("Student_Knows", "Python", "Knows Python"),
    ("Student_Knows", "C++", "Knows C++"),
    ("Student_Knows", "C", "Knows C"),
    ("Student_Knows", "Java", "Knows Java"),
    ("Student_Knows", "JavaScript", "Knows JavaScript"),
    ("Student_Knows", "SQL", "Knows SQL"),
    ("Student_Tech", "Statistics", "Knows Statistics"),
    ("Student_Tech", "Mathematics", "Knows Mathematics"),
    ("Student_Tech", "Data_Structures_and_Algorithms", "Knows DSA"),
    ("Student_Tech", "Object_Oriented_Programming", "Knows OOP"),
    ("Student_Tech", "Database_Management", "Knows DBMS"),
    ("Student_Tech", "Computer_Networks", "Knows Computer Networks"),
    ("Student_Tech", "Operating_Systems", "Knows Operating Systems"),
    ("Student_Tech", "Web_Development_Fundamentals", "Knows Web Development"),
    ("Student_Interested", "Artificial_Intelligence", "Interested in AI"),
    ("Student_Interested", "Machine_Learning", "Interested in ML"),
    ("Student_Interested", "Data_Science", "Interested in Data Science"),
    ("Student_Interested", "Web_Development", "Interested in Web Dev"),
    ("Student_Interested", "Cybersecurity", "Interested in Cybersecurity"),
    ("Student_Interested", "Software_Engineering", "Interested in Software Eng"),
    ("Student_Interested", "Mobile_App_Development", "Interested in Mobile Apps"),
    ("Student_Interested", "Robotics", "Interested in Robotics"),
    ("Student_Interested", "Game_Development", "Interested in Game Dev"),
    ("Student_Interested", "UI_UX_Design", "Interested in UI/UX Design"),
    ("Student_Goal", "Database_Administrator", "Goal: Database Administrator"),
]


def render(db: DatabaseManager) -> None:
    render_hero(
        "AI Reasoning Simulator",
        "Interactive sandbox built for live laboratory demonstrations: assert arbitrary initial facts, "
        "choose Forward Chaining or Backward Chaining, run inference step by step, and inspect "
        "activated rules, conflict resolution, and newly derived conclusions.",
        badge="Module 9 • Interactive Lab Demo",
    )

    rules = db.load_rules(enabled_only=True)
    engine = InferenceEngine(rules)

    def _apply_preset(tokens: list[str]) -> None:
        token_set = set(tokens)
        st.session_state["sim_selected"] = list(tokens)
        for pred, obj, _ in PRESET_FACTS:
            tk = f"{pred}|{obj}"
            st.session_state[f"sim_cb_{tk}"] = tk in token_set

    # Preset Scenario Loader
    st.markdown('<div class="section-title">1. Choose Quick Preset or Toggle Initial Facts</div>', unsafe_allow_html=True)
    p1, p2, p3, p4 = st.columns(4)
    if p1.button("🤖 AI / ML Student", width="stretch"):
        _apply_preset([
            "Student_Knows|Python", "Student_Tech|Statistics", "Student_Tech|Mathematics",
            "Student_Interested|Artificial_Intelligence", "Student_Interested|Machine_Learning",
        ])
    if p2.button("🌐 Web Dev Student", width="stretch"):
        _apply_preset([
            "Student_Knows|JavaScript", "Student_Tech|Web_Development_Fundamentals",
            "Student_Interested|Web_Development", "Student_Interested|UI_UX_Design",
        ])
    if p3.button("🛡️ Cybersecurity Student", width="stretch"):
        _apply_preset([
            "Student_Knows|C", "Student_Tech|Computer_Networks",
            "Student_Tech|Operating_Systems", "Student_Interested|Cybersecurity",
        ])
    if p4.button("🧹 Clear All Facts", width="stretch"):
        _apply_preset([])

    current_keys = set(
        st.session_state.get(
            "sim_selected",
            ["Student_Knows|Python", "Student_Tech|Statistics", "Student_Interested|Artificial_Intelligence"],
        )
    )

    # Checkbox grid
    cols = st.columns(3)
    chosen_keys = []
    for i, (pred, obj, label) in enumerate(PRESET_FACTS):
        token = f"{pred}|{obj}"
        with cols[i % 3]:
            if st.checkbox(label, value=(token in current_keys), key=f"sim_cb_{token}"):
                chosen_keys.append(token)
    st.session_state["sim_selected"] = chosen_keys

    # Optional custom ground fact
    with st.expander("➕ Assert Custom Symbolic Fact"):
        cc1, cc2, cc3 = st.columns(3)
        c_pred = cc1.text_input("Predicate", value="Student_Knows", key="sim_cp")
        c_subj = cc2.text_input("Subject", value="Student1", key="sim_cs")
        c_obj = cc3.text_input("Object", value="", placeholder="e.g., Rust", key="sim_co")
    sim_kb = db.load_domain_kb()
    for token in chosen_keys:
        p, o = token.split("|", 1)
        sim_kb.add_fact(Fact(predicate=p, subject="Student1", object=o, source="simulator"))
    if c_obj.strip():
        sim_kb.add_fact(Fact(predicate=c_pred.strip(), subject=c_subj.strip(), object=c_obj.strip(), source="simulator"))

    # Algorithm Selector
    st.markdown('<div class="section-title">2. Select Algorithm & Run Inference</div>', unsafe_allow_html=True)
    m1, m2, m3 = st.columns([1.4, 1.4, 1])
    mode = m1.radio("Inference Algorithm", ["Forward Chaining", "Backward Chaining"], horizontal=True)
    if mode == "Forward Chaining":
        strategy = m2.selectbox("Conflict Strategy", ["Priority + Specificity", "Specificity First", "Rule Order"])
        run_now = m3.button("▶️ Run Simulation", type="primary", width="stretch")
    else:
        goals = sorted({
            (r.conclusion.predicate, r.conclusion.object)
            for r in rules
            if r.conclusion.predicate.startswith(("Recommend_", "Foundation_"))
        })
        sel_goal = m2.selectbox(
            "Target Goal",
            goals,
            format_func=lambda pair: f"{pair[0]}(Student1, {pair[1]})",
        )
        run_now = m3.button("▶️ Verify Goal", type="primary", width="stretch")

    # Display Results
    if run_now or st.session_state.get("sim_has_run"):
        st.session_state["sim_has_run"] = True
        st.markdown('<div class="section-title">3. Simulation Output</div>', unsafe_allow_html=True)

        if mode == "Forward Chaining":
            res = engine.forward_chain(sim_kb, conflict_strategy=strategy)
            if run_now:
                db.log_reasoning_run(
                    student_id=None,
                    student_label="Simulator Session",
                    algorithm="Simulator",
                    goal="Forward Chaining Sandbox",
                    result=f"{len(res.derived_facts)} derived fact(s)",
                    rules_fired_count=len(res.triggered_rule_ids),
                    derived_facts_count=len(res.derived_facts),
                )
            st.success(f"Completed in **{len(res.steps)} step(s)** | Derived **{len(res.derived_facts)} new fact(s)** | {res.halted_reason}")

            sc1, sc2 = st.columns([1, 1.3])
            with sc1:
                st.markdown("**Initial Asserted Facts:**")
                init_student = [f.to_logic_str() for f in res.initial_facts if f.source == "simulator"]
                st.code("\n".join(init_student) or "None selected", language="prolog")
                st.markdown("**Final Derived Facts:**")
                if res.derived_facts:
                    st.code("\n".join(f"[{f.derived_by}] {f.to_logic_str()}" for f in res.derived_facts), language="prolog")
                else:
                    st.warning("No new conclusions derived.")
            with sc2:
                st.markdown("**Step-by-Step Activation Log:**")
                for s in res.steps:
                    st.markdown(
                        f"""
                        <div class="trace-step proven">
                            <b>Step {s.step_number}:</b> <code>{s.selected_rule_id}</code> ({s.selected_rule_name})<br/>
                            <span style="font-size:0.82rem;">Derived: {render_pills([s.derived_fact.to_logic_str()], 'teal')}</span><br/>
                            <span style="font-size:0.78rem; color:#475569;">{s.resolution_reason}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
        else:
            g_pred, g_obj = sel_goal
            goal = Fact(predicate=g_pred, subject="Student1", object=g_obj, source="goal")
            bw = engine.backward_chain(goal, sim_kb)
            if run_now:
                db.log_reasoning_run(
                    student_id=None,
                    student_label="Simulator Session",
                    algorithm="Simulator",
                    goal=goal.to_logic_str(),
                    result="TRUE" if bw.proven else "FALSE",
                    rules_fired_count=len(bw.rules_used),
                    derived_facts_count=1 if bw.proven else 0,
                )
            if bw.proven:
                st.success(f"VERDICT: **TRUE** — `{goal.to_logic_str()}` was established via rules: {', '.join(bw.rules_used)}")
            else:
                st.error(f"VERDICT: **FALSE** — `{goal.to_logic_str()}` could not be proven with the asserted facts.")
            st.code("\n".join(format_proof_tree_text(bw.proof_tree)), language="text")
            with st.expander("Full Recursive Trace"):
                st.code("\n".join(bw.steps_log), language="text")
