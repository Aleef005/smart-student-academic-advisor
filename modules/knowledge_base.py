"""Modules 3 & 4: Knowledge Base & Knowledge Representation."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from core.knowledge_representation import humanize
from database.db_manager import DatabaseManager
from modules.ui_helpers import build_rule_condition_str, render_hero, render_pills, render_rule_html


def render(db: DatabaseManager) -> None:
    render_hero(
        "Knowledge Base & Representation",
        "Inspect and manage structured domain facts, multi-hop IF-THEN production rules, "
        "Semantic Network triples, First-Order Logic axioms, and the Academic Catalog.",
        badge="Modules 3 & 4 • Knowledge Representation",
    )

    tabs = st.tabs([
        "Fact-Based Representation",
        "Production Rules (IF-THEN)",
        "Semantic Network",
        "First-Order Logic (FOL)",
        "Specializations & Careers",
    ])

    # ---- TAB 1: FACTS ----
    with tabs[0]:
        categories = ["All"] + db.list_fact_categories()
        fc1, fc2 = st.columns([1, 2])
        with fc1:
            sel_cat = st.selectbox("Filter by Category", categories)
        with fc2:
            search = st.text_input("Search facts (predicate, subject, object, description)", "")

        facts = db.list_facts(category=sel_cat, search=search)
        st.caption(f"Showing **{len(facts)}** structured facts in Predicate(Subject, Object) form.")
        if facts:
            df = pd.DataFrame(
                [
                    {
                        "ID": f["fact_id"],
                        "Logical Fact": f"{f['predicate']}({f['subject']}, {f['object']})",
                        "Category": f["category"],
                        "Description": f["description"],
                    }
                    for f in facts
                ]
            )
            st.dataframe(df, width="stretch", hide_index=True, height=360)

        with st.expander("➕ Quick Add Fact to Knowledge Base"):
            with st.form("kb_quick_add_fact"):
                c1, c2, c3 = st.columns(3)
                pred = c1.text_input("Predicate", placeholder="e.g., Used_For / Requires")
                subj = c2.text_input("Subject", placeholder="e.g., Python")
                obj = c3.text_input("Object", placeholder="e.g., Computer_Vision")
                c4, c5 = st.columns([1, 2])
                cat = c4.text_input("Category", value="Programming Language")
                desc = c5.text_input("Description", placeholder="Short academic explanation")
                if st.form_submit_button("Add Fact", type="primary"):
                    ok, msg = db.add_fact(pred, subj, obj, category=cat, description=desc)
                    if ok:
                        st.success(msg + " (Immediately active in future inference runs.)")
                        st.rerun()
                    else:
                        st.error(msg)

    # ---- TAB 2: PRODUCTION RULES ----
    with tabs[1]:
        rules = db.list_rule_dicts()
        rc1, rc2 = st.columns([1, 2])
        with rc1:
            rule_cats = ["All"] + sorted({r["category"] for r in rules})
            r_cat = st.selectbox("Filter Rules by Category", rule_cats)
        with rc2:
            r_search = st.text_input("Search rules by ID, name, or conclusion", "")

        filtered = [
            r
            for r in rules
            if (r_cat == "All" or r["category"] == r_cat)
            and (
                not r_search.strip()
                or r_search.lower() in r["rule_id"].lower()
                or r_search.lower() in r["name"].lower()
                or r_search.lower() in r["conclusion_object"].lower()
            )
        ]
        st.caption(f"Displaying **{len(filtered)}** of **{len(rules)}** production rules (sorted by priority descending).")

        for r in filtered:
            cond_str = build_rule_condition_str(r)
            conc_str = f"{r['conclusion_predicate']}({r['conclusion_subject']}, {r['conclusion_object']})"
            status_pill = '<span class="pill pill-green">Active</span>' if r["enabled"] else '<span class="pill pill-rose">Disabled</span>'
            st.markdown(
                f"""
                <div class="info-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                        <h4 style="margin:0;">{r['rule_id']}: {r['name']}</h4>
                        <div>
                            {status_pill}
                            <span class="pill pill-blue">{r['category']}</span>
                            <span class="pill pill-amber">Priority {r['priority']}</span>
                            <span class="pill pill-teal">{len(r['conditions'])} Conds</span>
                        </div>
                    </div>
                    {render_rule_html(r['rule_id'], cond_str, conc_str)}
                    <p>{r['explanation_template'] or r['description']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ---- TAB 3: SEMANTIC NETWORK ----
    with tabs[2]:
        kb = db.load_domain_kb()
        edges = kb.to_semantic_edges()
        st.caption(f"Semantic Network contains **{len(edges)}** directed labeled triples (`Source → Relation → Target`).")
        rel_types = ["All"] + sorted({e.relation for e in edges})
        sel_rel = st.selectbox("Filter Relationship Type", rel_types)
        shown = [e for e in edges if sel_rel == "All" or e.relation == sel_rel]
        edge_df = pd.DataFrame(
            [
                {
                    "Source Node": humanize(e.source),
                    "Source Type": e.source_type,
                    "Relation": f"→ {humanize(e.relation)} →",
                    "Target Node": humanize(e.target),
                    "Target Type": e.target_type,
                    "Meaning": e.description,
                }
                for e in shown
            ]
        )
        st.dataframe(edge_df, width="stretch", hide_index=True, height=400)

    # ---- TAB 4: FIRST-ORDER LOGIC ----
    with tabs[3]:
        fol_items = db.list_fol_statements()
        st.caption(
            "Formal First-Order Predicate Logic axioms demonstrating universal (`∀`), existential (`∃`), "
            "conjunction (`∧`), negation (`¬`), and implication (`→`)."
        )
        for item in fol_items:
            st.markdown(
                f"""
                <div class="info-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <h4 style="margin:0;">{item.title}</h4>
                        <span class="pill pill-blue">{item.category}</span>
                    </div>
                    <div class="rule-box" style="font-size:0.95rem; color:#93C5FD;">{item.formula}</div>
                    <p><b>Natural Language:</b> {item.english}</p>
                    <p style="margin-top:0.25rem; color:#64748B;"><b>Explanation:</b> {item.explanation}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ---- TAB 5: SPECIALIZATIONS & CAREERS ----
    with tabs[4]:
        item_type = st.radio("Catalog View", ["Specialization", "Career"], horizontal=True)
        entries = db.list_catalog(item_type=item_type)
        for entry in entries:
            st.markdown(
                f"""
                <div class="info-card">
                    <h4>{entry['name']} <span class="pill pill-slate">{entry['code']}</span></h4>
                    <p style="margin-bottom:0.45rem;">{entry['summary']}</p>
                    <div style="font-size:0.84rem;">
                        <b>Languages:</b> {render_pills(entry['required_languages'], 'blue')}
                        <b>Skills:</b> {render_pills(entry['required_skills'], 'teal')}
                        <b>Subjects:</b> {render_pills(entry['recommended_subjects'], 'amber')}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
