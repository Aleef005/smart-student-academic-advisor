"""Module 6 & 7: Recommendation System + Explanation Facility."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from core.explanation_engine import explain_derived_fact
from core.inference_engine import InferenceEngine
from core.knowledge_representation import humanize
from database.db_manager import DatabaseManager
from modules.ui_helpers import (
    format_student_facts_summary,
    get_active_student_and_kb,
    render_hero,
    render_pills,
)


def render(db: DatabaseManager) -> None:
    render_hero(
        "Recommendation System & Explanation Facility",
        "Generates academic specializations, programming languages, subjects, career paths, and "
        "skill-gap analyses strictly by firing IF-THEN production rules via Forward Chaining. "
        "Every conclusion exposes its complete HOW reasoning trace.",
        badge="Modules 6 & 7 • Inference-Driven Advising",
    )

    profile, kb = get_active_student_and_kb(db, include_domain_facts=True)
    rules = db.load_rules(enabled_only=True)
    catalog_map = db.get_catalog_map()

    top_l, top_r = st.columns([2.2, 1])
    with top_l:
        st.info(f"**Evaluating Student:** {format_student_facts_summary(profile)}")
    with top_r:
        strategy = st.selectbox(
            "Conflict Resolution Strategy",
            ["Priority + Specificity", "Specificity First", "Rule Order"],
            index=0,
        )

    st.markdown(
        """
        <div class="disclaimer-box">
            <b>Important Distinction:</b> Compatibility scores represent the percentage of satisfied
            IF-THEN rule conditions (<code>matched / total × 100%</code>). They are deterministic
            <b>rule-based compatibility scores</b> — <u>NOT</u> statistical probabilities or ML predictions.
        </div>
        """,
        unsafe_allow_html=True,
    )

    engine = InferenceEngine(rules)
    fw_result = engine.forward_chain(kb, conflict_strategy=strategy)

    # Deduplicated rule evaluations across all recommendation categories
    spec_evals = engine.score_rules_by_predicate(fw_result.final_kb, "Recommend_Specialization", "Student1")
    career_evals = engine.score_rules_by_predicate(fw_result.final_kb, "Recommend_Career", "Student1")
    lang_facts = fw_result.recommendations_by_predicate("Recommend_Language")
    subj_facts = fw_result.recommendations_by_predicate("Recommend_Subject")
    derived_specs = fw_result.recommendations_by_predicate("Recommend_Specialization")
    derived_careers = fw_result.recommendations_by_predicate("Recommend_Career")
    foundations = fw_result.recommendations_by_predicate("Foundation_Ready")

    # Persist run button
    if st.button("💾 Save This Recommendation Run to Database History", width="content"):
        label = profile.get("name") or profile.get("student_code") or "Student1"
        sid = profile.get("student_id")
        for f in derived_specs:
            match_ev = next((e for e in spec_evals if e.target_item == f.object), None)
            db.log_recommendation(
                student_id=sid,
                student_label=label,
                rec_type="Specialization",
                recommended_item=f.object,
                compatibility_score=match_ev.compatibility_score if match_ev else 100.0,
                matched_conditions=match_ev.matched_conditions if match_ev else [],
                missing_conditions=match_ev.missing_conditions if match_ev else [],
                triggered_rules=[f.derived_by] if f.derived_by else [],
                explanation=explain_derived_fact(f, fw_result),
            )
        for f in derived_careers:
            db.log_recommendation(
                student_id=sid,
                student_label=label,
                rec_type="Career",
                recommended_item=f.object,
                compatibility_score=100.0,
                matched_conditions=[],
                missing_conditions=[],
                triggered_rules=[f.derived_by] if f.derived_by else [],
                explanation=explain_derived_fact(f, fw_result),
            )
        db.log_reasoning_run(
            student_id=sid,
            student_label=label,
            algorithm="Forward Chaining",
            goal="Full Academic Recommendation",
            result=f"{len(derived_specs)} specialization(s), {len(derived_careers)} career(s)",
            rules_fired_count=len(fw_result.triggered_rule_ids),
            derived_facts_count=len(fw_result.derived_facts),
            trace_payload={"rules": fw_result.triggered_rule_ids, "strategy": strategy},
        )
        st.success("Saved recommendations and reasoning trace to SQLite history!")

    # Summary KPI strip
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Foundations Derived", len(foundations))
    m2.metric("Specializations Fired", len(derived_specs))
    m3.metric("Careers Fired", len(derived_careers))
    m4.metric("Rules Triggered", len(fw_result.triggered_rule_ids))

    tabs = st.tabs([
        "A. Specializations",
        "B. Languages & Subjects",
        "C. Career Paths",
        "D. Skill Gap Analysis",
        "E. Explanation Facility (HOW)",
    ])

    # ---- TAB A: SPECIALIZATIONS ----
    with tabs[0]:
        if derived_specs:
            st.success(
                f"Inference engine derived **{len(derived_specs)} recommended specialization(s)** "
                f"after **{len(fw_result.steps)}** reasoning step(s)."
            )
        else:
            st.warning(
                "No specialization rule was completely satisfied with the current facts. "
                "Review partial compatibility matches below to see missing prerequisites."
            )

        for ev in spec_evals:
            entry = catalog_map.get(ev.target_item, {})
            title = entry.get("name", humanize(ev.target_item))
            summary = entry.get("summary", ev.rule.description)
            card_cls = "verified" if ev.satisfied else "partial"
            status_badge = (
                '<span class="pill pill-green">✓ RULE SATISFIED (DERIVED)</span>'
                if ev.satisfied
                else '<span class="pill pill-amber">◐ PARTIAL MATCH</span>'
            )
            st.markdown(
                f"""
                <div class="rec-card {card_cls}">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                        <h4 style="margin:0; font-size:1.08rem; color:#0F172A;">{title}</h4>
                        <div>{status_badge} <span class="pill pill-blue">Compatibility: {ev.compatibility_score:.0f}%</span></div>
                    </div>
                    <p style="color:#475569; margin:0.4rem 0 0.55rem 0; font-size:0.9rem;">{summary}</p>
                    <div style="font-size:0.84rem;">
                        <b>Rule:</b> <code>{ev.rule.rule_id}</code> ({ev.rule.name})<br/>
                        <b>Matched Conditions:</b> {render_pills(ev.matched_conditions, 'green')}<br/>
                        <b>Missing Conditions:</b> {render_pills(ev.missing_conditions, 'rose')}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Compatibility chart
        chart_df = pd.DataFrame(
            [
                {
                    "Specialization": catalog_map.get(e.target_item, {}).get("name", humanize(e.target_item)),
                    "Compatibility Score (%)": e.compatibility_score,
                    "Status": "Fully Satisfied" if e.satisfied else "Partial Match",
                }
                for e in spec_evals
            ]
        )
        fig = px.bar(
            chart_df,
            x="Compatibility Score (%)",
            y="Specialization",
            color="Status",
            orientation="h",
            color_discrete_map={"Fully Satisfied": "#059669", "Partial Match": "#D97706"},
            title="Rule-Based Specialization Compatibility Scores (Not Statistical Probabilities)",
        )
        fig.update_layout(
            height=max(320, len(chart_df) * 32),
            yaxis={"categoryorder": "total ascending"},
            xaxis_range=[0, 105],
            plot_bgcolor="white",
            paper_bgcolor="white",
        )
        st.plotly_chart(fig, width="stretch")

    # ---- TAB B: LANGUAGES & SUBJECTS ----
    with tabs[1]:
        cl, cr = st.columns(2)
        with cl:
            st.markdown('<div class="section-title">Recommended Programming Languages</div>', unsafe_allow_html=True)
            if lang_facts:
                for lf in lang_facts:
                    used_for = [humanize(x.object) for x in db.load_domain_kb().query("Used_For", subject=lf.object)]
                    st.markdown(
                        f"""
                        <div class="info-card">
                            <h4>{humanize(lf.object)} <span class="pill pill-blue">Rule {lf.derived_by}</span></h4>
                            <p>{lf.description}</p>
                            <div style="margin-top:0.4rem;">{render_pills(used_for, 'teal')}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No language rules fired directly. Trigger a specialization rule (or add Python/Java/JS/SQL skills) to derive language recommendations.")

        with cr:
            st.markdown('<div class="section-title">Recommended Academic Subjects</div>', unsafe_allow_html=True)
            if subj_facts:
                for sf in subj_facts:
                    st.markdown(
                        f"""
                        <div class="info-card">
                            <h4>{humanize(sf.object)} <span class="pill pill-teal">Rule {sf.derived_by}</span></h4>
                            <p>{sf.description}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No academic subject rules fired directly yet.")

    # ---- TAB C: CAREER PATHS ----
    with tabs[2]:
        if derived_careers:
            st.success(f"Derived **{len(derived_careers)} career path(s)** via multi-hop chaining from recommended specializations.")
        for ce in career_evals:
            entry = catalog_map.get(ce.target_item, {})
            title = entry.get("name", humanize(ce.target_item))
            summary = entry.get("summary", ce.rule.description)
            cls = "verified" if ce.satisfied else "partial"
            badge = (
                '<span class="pill pill-green">✓ DERIVED CAREER</span>'
                if ce.satisfied
                else f'<span class="pill pill-amber">{ce.compatibility_score:.0f}% Rule Match</span>'
            )
            st.markdown(
                f"""
                <div class="rec-card {cls}">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                        <h4 style="margin:0; color:#0F172A;">{title}</h4>
                        <div>{badge}</div>
                    </div>
                    <p style="color:#475569; margin:0.35rem 0;">{summary}</p>
                    <div style="font-size:0.83rem;">
                        <b>Required Languages:</b> {render_pills(entry.get('required_languages', []), 'blue')}
                        <b>Core Skills:</b> {render_pills(entry.get('required_skills', []), 'teal')}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ---- TAB D: SKILL GAP ANALYSIS ----
    with tabs[3]:
        spec_options = [e.target_item for e in spec_evals]
        if spec_options:
            chosen_spec = st.selectbox(
                "Select Specialization to Analyze Prerequisite Gaps:",
                options=spec_options,
                format_func=lambda c: catalog_map.get(c, {}).get("name", humanize(c)),
            )
            entry = catalog_map.get(chosen_spec, {})
            gap = engine.analyze_skill_gap(chosen_spec, entry, fw_result.final_kb, "Student1")

            gc1, gc2 = st.columns(2)
            with gc1:
                st.markdown(
                    f"""
                    <div class="info-card" style="border-left:4px solid #059669;">
                        <h4>Existing Prerequisite Skills ({len(gap.existing_skills)})</h4>
                        <div>{render_pills(gap.existing_skills, 'green')}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with gc2:
                st.markdown(
                    f"""
                    <div class="info-card" style="border-left:4px solid #E11D48;">
                        <h4>Missing Prerequisite Skills ({len(gap.missing_skills)})</h4>
                        <div>{render_pills(gap.missing_skills, 'rose')}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown('<div class="section-title">Suggested Learning Path</div>', unsafe_allow_html=True)
            for idx, step in enumerate(gap.learning_path, start=1):
                st.markdown(
                    f"""
                    <div class="trace-step">
                        <b>Step {idx}:</b> {step}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No specializations available in catalog.")

    # ---- TAB E: EXPLANATION FACILITY ----
    with tabs[4]:
        st.markdown(
            "Every derived fact below includes a complete **HOW explanation**: "
            "base student facts, intermediate multi-hop facts, activated rule IDs, priority, and conclusion."
        )
        all_derived = fw_result.derived_facts
        if not all_derived:
            st.warning("No new facts were derived for the current student profile.")
        else:
            for idx, dfact in enumerate(all_derived, start=1):
                with st.expander(
                    f"{idx}. {dfact.to_readable()}  [Rule {dfact.derived_by}]",
                    expanded=(idx <= 3),
                ):
                    st.code(explain_derived_fact(dfact, fw_result), language="text")
