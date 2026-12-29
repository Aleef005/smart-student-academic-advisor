"""Module 10: Administration Panel for Knowledge Base Management."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from database.db_manager import DatabaseManager
from modules.ui_helpers import build_rule_condition_str, render_hero, render_rule_html


def _parse_csv(text: str) -> list[str]:
    return [x.strip() for x in text.split(",") if x.strip()]


def render(db: DatabaseManager) -> None:
    render_hero(
        "Administration Panel",
        "Manage the live SQLite Knowledge Base: add, edit, or delete Facts, IF-THEN Production Rules, "
        "Academic Specializations, and Career Paths. Every change immediately affects subsequent "
        "Forward and Backward Chaining inference runs.",
        badge="Module 10 • Dynamic KB Administration",
    )

    tabs = st.tabs([
        "Manage Facts",
        "Manage Production Rules",
        "Specializations & Careers",
        "Reasoning History & Reset",
    ])

    # ---- TAB 1: FACTS CRUD ----
    with tabs[0]:
        facts = db.list_facts()
        fc1, fc2 = st.columns([1.2, 1])

        with fc1:
            st.markdown('<div class="section-title">Add New Knowledge Fact</div>', unsafe_allow_html=True)
            with st.form("admin_add_fact"):
                a1, a2, a3 = st.columns(3)
                pred = a1.text_input("Predicate *", placeholder="Used_For")
                subj = a2.text_input("Subject *", placeholder="Python")
                obj = a3.text_input("Object *", placeholder="NLP")
                a4, a5, a6 = st.columns(3)
                cat = a4.selectbox("Category", ["Programming Language", "Prerequisite", "Taxonomy", "Career", "Academic Subject", "General"])
                stype = a5.selectbox("Subject Type", ["Language", "Subject", "Skill", "Specialization", "Career", "Concept"])
                otype = a6.selectbox("Object Type", ["Specialization", "Subject", "Skill", "Language", "Career", "Concept"])
                desc = st.text_input("Description", placeholder="Meaning of this relationship")
                if st.form_submit_button("➕ Save Fact", type="primary"):
                    ok, msg = db.add_fact(pred, subj, obj, cat, stype, otype, desc)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        with fc2:
            st.markdown('<div class="section-title">Edit / Delete Existing Fact</div>', unsafe_allow_html=True)
            if facts:
                fact_map = {f["fact_id"]: f for f in facts}
                chosen_id = st.selectbox(
                    "Select Fact",
                    options=list(fact_map.keys()),
                    format_func=lambda fid: f"#{fid}: {fact_map[fid]['predicate']}({fact_map[fid]['subject']}, {fact_map[fid]['object']})",
                )
                sel = fact_map[chosen_id]
                with st.form("admin_edit_fact"):
                    ep = st.text_input("Predicate", value=sel["predicate"])
                    es = st.text_input("Subject", value=sel["subject"])
                    eo = st.text_input("Object", value=sel["object"])
                    ec = st.text_input("Category", value=sel["category"])
                    ed = st.text_input("Description", value=sel["description"] or "")
                    b1, b2 = st.columns(2)
                    update_btn = b1.form_submit_button("💾 Update Fact", width="stretch")
                    delete_btn = b2.form_submit_button("🗑️ Delete Fact", width="stretch")
                    if update_btn:
                        ok, msg = db.update_fact(chosen_id, ep, es, eo, ec, sel["subject_type"], sel["object_type"], ed)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    if delete_btn:
                        if db.delete_fact(chosen_id):
                            st.success(f"Deleted fact #{chosen_id}.")
                            st.rerun()
                        else:
                            st.error("Failed to delete fact.")

        st.markdown(f"**All Stored Knowledge Facts ({len(facts)})**")
        if facts:
            st.dataframe(
                pd.DataFrame(facts)[["fact_id", "predicate", "subject", "object", "category", "description"]],
                width="stretch",
                hide_index=True,
                height=300,
            )

    # ---- TAB 2: RULES CRUD ----
    with tabs[1]:
        rules = db.list_rule_dicts()
        st.markdown('<div class="section-title">Add New IF-THEN Production Rule</div>', unsafe_allow_html=True)
        st.caption(
            "Enter one condition per line using format: `Predicate, Subject, Object, Label` "
            "(Subject defaults to `?s` for any student). Example: `Student_Knows, ?s, Python, Knows Python`"
        )
        with st.form("admin_add_rule"):
            r1, r2, r3, r4 = st.columns([0.9, 1.8, 1, 0.8])
            new_id = r1.text_input("Rule ID *", placeholder="R41")
            new_name = r2.text_input("Rule Name *", placeholder="Custom NLP Track")
            new_cat = r3.selectbox("Category", ["Foundation", "Specialization", "Career", "Language", "Subject", "Meta"])
            new_prio = r4.number_input("Priority", min_value=1, max_value=100, value=90)

            cond_text = st.text_area(
                "IF Conditions (one per line) *",
                value="Student_Knows, ?s, Python, Knows Python\nStudent_Interested, ?s, Artificial_Intelligence, Interested in AI",
                height=95,
            )
            c1, c2, c3 = st.columns(3)
            conc_pred = c1.text_input("THEN Predicate *", value="Recommend_Specialization")
            conc_subj = c2.text_input("THEN Subject", value="?s")
            conc_obj = c3.text_input("THEN Object *", placeholder="Natural_Language_Processing")
            expl = st.text_input("Explanation Template", placeholder="Explains why this rule fires.")

            if st.form_submit_button("➕ Create Rule", type="primary"):
                parsed_conds = []
                parse_err = None
                for line in cond_text.splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    parts = [p.strip() for p in line.split(",")]
                    if len(parts) < 3:
                        parse_err = f"Invalid condition line: '{line}'. Expected: Predicate, Subject, Object[, Label]"
                        break
                    negated = parts[0].startswith("!")
                    p_name = parts[0].lstrip("!").strip()
                    parsed_conds.append(
                        {
                            "predicate": p_name,
                            "subject": parts[1] or "?s",
                            "object": parts[2],
                            "negated": negated,
                            "label": parts[3] if len(parts) >= 4 else "",
                        }
                    )
                if parse_err:
                    st.error(parse_err)
                else:
                    ok, msg = db.save_rule(
                        rule_id=new_id,
                        name=new_name,
                        description=expl,
                        conclusion_predicate=conc_pred,
                        conclusion_subject=conc_subj,
                        conclusion_object=conc_obj,
                        priority=int(new_prio),
                        category=new_cat,
                        explanation_template=expl,
                        conditions=parsed_conds,
                        enabled=True,
                        is_update=False,
                    )
                    if ok:
                        st.success(msg + " (Ready for inference immediately!)")
                        st.rerun()
                    else:
                        st.error(msg)

        st.markdown('<div class="section-title">Edit, Toggle, or Delete Existing Rule</div>', unsafe_allow_html=True)
        if rules:
            rule_map = {r["rule_id"]: r for r in rules}
            sel_rid = st.selectbox(
                "Choose Rule to Manage:",
                options=list(rule_map.keys()),
                format_func=lambda rid: f"{rid}: {rule_map[rid]['name']} ({'Enabled' if rule_map[rid]['enabled'] else 'Disabled'})",
            )
            sr = rule_map[sel_rid]
            st.markdown(
                render_rule_html(
                    sr["rule_id"],
                    build_rule_condition_str(sr),
                    f"{sr['conclusion_predicate']}({sr['conclusion_subject']}, {sr['conclusion_object']})",
                ),
                unsafe_allow_html=True,
            )

            default_cond_lines = "\n".join(
                f"{'!' if c['negated'] else ''}{c['predicate']}, {c['subject']}, {c['object']}, {c.get('label', '')}"
                for c in sr["conditions"]
            )
            with st.form("admin_edit_rule"):
                er1, er2, er3 = st.columns([2, 1, 0.8])
                e_name = er1.text_input("Rule Name", value=sr["name"])
                e_cat = er2.text_input("Category", value=sr["category"])
                e_prio = er3.number_input("Priority", min_value=1, max_value=100, value=int(sr["priority"]))
                e_enabled = st.checkbox("Rule Enabled", value=bool(sr["enabled"]))
                e_conds = st.text_area("Conditions (one per line)", value=default_cond_lines, height=90)
                ec1, ec2, ec3 = st.columns(3)
                e_cp = ec1.text_input("THEN Predicate", value=sr["conclusion_predicate"])
                e_cs = ec2.text_input("THEN Subject", value=sr["conclusion_subject"])
                e_co = ec3.text_input("THEN Object", value=sr["conclusion_object"])
                e_expl = st.text_input("Explanation", value=sr["explanation_template"] or "")

                ub1, ub2 = st.columns(2)
                do_upd = ub1.form_submit_button("💾 Save Rule Changes", width="stretch")
                do_del = ub2.form_submit_button("🗑️ Delete Rule", width="stretch")
                if do_upd:
                    parsed = []
                    bad = None
                    for ln in e_conds.splitlines():
                        ln = ln.strip()
                        if not ln:
                            continue
                        pts = [p.strip() for p in ln.split(",")]
                        if len(pts) < 3:
                            bad = f"Invalid condition line: '{ln}'."
                            break
                        neg = pts[0].startswith("!")
                        parsed.append(
                            {
                                "predicate": pts[0].lstrip("!").strip(),
                                "subject": pts[1] or "?s",
                                "object": pts[2],
                                "negated": neg,
                                "label": pts[3] if len(pts) >= 4 else "",
                            }
                        )
                    if bad:
                        st.error(bad)
                    else:
                        ok, msg = db.save_rule(
                            rule_id=sel_rid,
                            name=e_name,
                            description=e_expl,
                            conclusion_predicate=e_cp,
                            conclusion_subject=e_cs,
                            conclusion_object=e_co,
                            priority=int(e_prio),
                            category=e_cat,
                            explanation_template=e_expl,
                            conditions=parsed,
                            enabled=e_enabled,
                            is_update=True,
                        )
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                if do_del:
                    if db.delete_rule(sel_rid):
                        st.success(f"Deleted rule {sel_rid}.")
                        st.rerun()
                    else:
                        st.error("Failed to delete rule.")

    # ---- TAB 3: SPECIALIZATIONS & CAREERS ----
    with tabs[2]:
        st.markdown('<div class="section-title">Add or Update Specialization / Career Entry</div>', unsafe_allow_html=True)
        with st.form("admin_catalog_form"):
            ct1, ct2, ct3 = st.columns([1, 1.3, 1.5])
            itype = ct1.selectbox("Type", ["Specialization", "Career"])
            code = ct2.text_input("Symbolic Code *", placeholder="Cloud_Computing")
            name = ct3.text_input("Display Name *", placeholder="Cloud Computing")
            summary = st.text_area("Summary", height=70)
            langs = st.text_input("Required Languages (comma-separated)", placeholder="Python, SQL")
            skills = st.text_input("Required Skills (comma-separated)", placeholder="Computer Networks, Operating Systems")
            prereqs = st.text_input("Prerequisites (comma-separated)", placeholder="Computer Networks, Linux")
            subjects = st.text_input("Recommended Subjects (comma-separated)", placeholder="Computer Networks, Software Engineering")
            lpath = st.text_area("Learning Path Steps (one per line)", height=70)
            if st.form_submit_button("💾 Save Catalog Entry", type="primary"):
                ok, msg = db.upsert_catalog_item(
                    {
                        "item_type": itype,
                        "code": code,
                        "name": name,
                        "summary": summary,
                        "required_languages": _parse_csv(langs),
                        "required_skills": _parse_csv(skills),
                        "recommended_subjects": _parse_csv(subjects),
                        "prerequisites": _parse_csv(prereqs),
                        "relevant_interests": [],
                        "learning_path": [s.strip() for s in lpath.splitlines() if s.strip()],
                    }
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        items = db.list_catalog()
        if items:
            st.markdown(f"**Catalog Entries ({len(items)})**")
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Type": x["item_type"],
                            "Code": x["code"],
                            "Name": x["name"],
                            "Languages": ", ".join(x["required_languages"]),
                            "Skills": ", ".join(x["required_skills"]),
                        }
                        for x in items
                    ]
                ),
                width="stretch",
                hide_index=True,
            )
            del_code = st.selectbox("Select entry to delete:", [x["code"] for x in items])
            if st.button("🗑️ Delete Selected Catalog Entry"):
                if db.delete_catalog_item(del_code):
                    st.success(f"Removed '{del_code}' from catalog.")
                    st.rerun()

    # ---- TAB 4: REASONING HISTORY & RESET ----
    with tabs[3]:
        st.markdown('<div class="section-title">Reasoning Engine Audit Log</div>', unsafe_allow_html=True)
        hist = db.get_reasoning_history(limit=40)
        if hist:
            st.dataframe(
                pd.DataFrame(hist)[
                    ["history_id", "algorithm", "student_label", "goal", "result", "rules_fired_count", "derived_facts_count", "created_at"]
                ],
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No inference logs recorded yet.")

        st.markdown('<div class="section-title">Database Maintenance</div>', unsafe_allow_html=True)
        st.warning(
            "Resetting restores all Knowledge Facts, Production Rules, Academic Catalog entries, "
            "and First-Order Logic axioms back to `data/initial_knowledge.json` (saved student profiles are preserved)."
        )
        if st.button("🔄 Reset Knowledge Base to Defaults"):
            db.reset_knowledge_base()
            st.success("Knowledge Base restored to initial seed state.")
            st.rerun()
