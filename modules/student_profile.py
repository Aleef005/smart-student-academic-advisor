"""Module 2: Student Profile."""

from __future__ import annotations

import re
import uuid

import streamlit as st

from core.knowledge_representation import student_profile_to_facts
from database.db_manager import DatabaseManager
from modules.ui_helpers import (
    CAREER_OPTIONS,
    COURSE_OPTIONS,
    DEPARTMENT_OPTIONS,
    INTEREST_OPTIONS,
    PROFICIENCY_LEVELS,
    PROGRAMMING_LANGUAGES,
    TECHNICAL_KNOWLEDGE_OPTIONS,
    YEAR_OPTIONS,
    navigate_to,
    render_hero,
)


def render(db: DatabaseManager) -> None:
    render_hero(
        "Student Profile",
        "Capture academic background, programming skill proficiency, technical foundations, "
        "personal interests, and career goals. Submitting translates your profile into symbolic "
        "facts for the Knowledge-Based Inference Engine.",
        badge="Module 2 • Fact Acquisition",
    )

    saved_students = db.list_students()
    if saved_students:
        with st.expander("📂 Load Saved or Demo Student Profile", expanded=False):
            labels = [f"{s['name']} ({s['student_code']}) — {s['department']}" for s in saved_students]
            selected_idx = st.selectbox("Choose a saved profile:", range(len(labels)), format_func=lambda i: labels[i])
            col_l1, col_l2 = st.columns([1, 3])
            with col_l1:
                if st.button("Load Selected Profile", type="primary", width="stretch"):
                    st.session_state["active_student"] = saved_students[selected_idx]
                    st.success(f"Loaded profile: **{saved_students[selected_idx]['name']}**")
                    st.rerun()
            with col_l2:
                st.caption(
                    "Use the pre-seeded AI, Web/UX, or Cybersecurity demo students during laboratory presentations "
                    "to immediately demonstrate rule activation."
                )

    current = st.session_state.get("active_student", {})
    default_skills = {
        lang: current.get("skills", {}).get(lang, "Not Familiar") for lang in PROGRAMMING_LANGUAGES
    }

    with st.form("student_profile_form", clear_on_submit=False):
        st.markdown('<div class="section-title">A. Academic Information</div>', unsafe_allow_html=True)
        ac1, ac2, ac3, ac4 = st.columns([1.4, 1.4, 1, 0.9])
        with ac1:
            name = st.text_input("Student Name (optional)", value=current.get("name", ""), placeholder="e.g., Ayesha Rahman")
        with ac2:
            dept_val = current.get("department", DEPARTMENT_OPTIONS[0])
            dept_idx = DEPARTMENT_OPTIONS.index(dept_val) if dept_val in DEPARTMENT_OPTIONS else 0
            department = st.selectbox("Department *", DEPARTMENT_OPTIONS, index=dept_idx)
        with ac3:
            year_val = current.get("academic_year", YEAR_OPTIONS[1])
            year_idx = YEAR_OPTIONS.index(year_val) if year_val in YEAR_OPTIONS else 0
            academic_year = st.selectbox("Academic Year *", YEAR_OPTIONS, index=year_idx)
        with ac4:
            cgpa_default = current.get("cgpa")
            cgpa_text = st.text_input(
                "CGPA / GPA (opt.)",
                value="" if cgpa_default is None else str(cgpa_default),
                placeholder="0.00 - 4.00",
            )

        completed_defaults = [c for c in current.get("completed_courses", []) if c in COURSE_OPTIONS]
        completed_courses = st.multiselect(
            "Completed Courses",
            options=COURSE_OPTIONS,
            default=completed_defaults,
            help="Select academic courses already completed.",
        )

        st.markdown('<div class="section-title">B. Programming Skills</div>', unsafe_allow_html=True)
        st.caption("Select your proficiency level (`Intermediate` and `Advanced` assert `Student_Knows` facts; `Beginner` asserts familiarity).")
        skill_cols = st.columns(3)
        selected_skills = {}
        for idx, lang in enumerate(PROGRAMMING_LANGUAGES):
            with skill_cols[idx % 3]:
                cur_level = default_skills.get(lang, "Not Familiar")
                lvl_idx = PROFICIENCY_LEVELS.index(cur_level) if cur_level in PROFICIENCY_LEVELS else 0
                selected_skills[lang] = st.selectbox(
                    f"{lang}",
                    options=PROFICIENCY_LEVELS,
                    index=lvl_idx,
                    key=f"skill_{lang}",
                )

        st.markdown('<div class="section-title">C. Technical Knowledge</div>', unsafe_allow_html=True)
        st.caption("Check all foundational computer science areas where you have working knowledge:")
        tech_defaults = set(current.get("technical_knowledge", []))
        tech_cols = st.columns(2)
        selected_tech = []
        for idx, tech in enumerate(TECHNICAL_KNOWLEDGE_OPTIONS):
            with tech_cols[idx % 2]:
                if st.checkbox(tech, value=(tech in tech_defaults), key=f"tech_{idx}"):
                    selected_tech.append(tech)

        st.markdown('<div class="section-title">D. Personal Interests</div>', unsafe_allow_html=True)
        int_defaults = [i for i in current.get("interests", []) if i in INTEREST_OPTIONS]
        selected_interests = st.multiselect(
            "Select one or more areas of interest *",
            options=INTEREST_OPTIONS,
            default=int_defaults,
        )

        st.markdown('<div class="section-title">E. Career Preferences</div>', unsafe_allow_html=True)
        car_defaults = [c for c in current.get("career_preferences", []) if c in CAREER_OPTIONS]
        selected_careers = st.multiselect(
            "Target Career Roles",
            options=CAREER_OPTIONS,
            default=car_defaults,
        )

        st.markdown("---")
        sub_col1, sub_col2 = st.columns([1.2, 2.5])
        with sub_col1:
            submitted = st.form_submit_button("✅ Submit Profile", type="primary", width="stretch")
        with sub_col2:
            st.caption("All inputs are validated before saving to SQLite and translating into symbolic logic facts.")

    if submitted:
        errors = []
        clean_name = name.strip() or "Anonymous Student"

        cgpa_val = None
        if cgpa_text.strip():
            try:
                cgpa_val = float(cgpa_text.strip())
                if not (0.0 <= cgpa_val <= 4.0):
                    errors.append("CGPA must be between 0.00 and 4.00.")
            except ValueError:
                errors.append("CGPA must be a valid number (e.g., 3.65).")

        if len(clean_name) > 80:
            errors.append("Student name must be 80 characters or fewer.")

        has_any_skill = any(lvl != "Not Familiar" for lvl in selected_skills.values())
        if not has_any_skill and not selected_tech:
            errors.append("Please indicate at least one programming skill or technical knowledge area.")

        if not selected_interests:
            errors.append("Please select at least one personal interest.")

        if errors:
            for err in errors:
                st.error(f"Validation Error: {err}")
        else:
            # Generate stable student code or reuse matching name's existing code
            slug = re.sub(r"[^A-Za-z0-9]+", "", clean_name).upper()[:6] or "STU"
            code = current.get("student_code") if (current.get("name") == clean_name and current.get("student_code")) else f"STU-{slug}-{uuid.uuid4().hex[:4].upper()}"
            profile = {
                "student_code": code,
                "name": clean_name,
                "department": department,
                "academic_year": academic_year,
                "cgpa": cgpa_val,
                "completed_courses": completed_courses,
                "skills": selected_skills,
                "technical_knowledge": selected_tech,
                "interests": selected_interests,
                "career_preferences": selected_careers,
            }
            sid = db.save_student(profile)
            profile["student_id"] = sid
            st.session_state["active_student"] = profile
            st.session_state["profile_saved_banner"] = (
                f"Profile saved to SQLite for **{clean_name}** (`{code}`). "
                f"Generated **{len(student_profile_to_facts(profile, student_symbol='Student1'))}** ground facts."
            )

    if st.session_state.get("profile_saved_banner"):
        st.success(st.session_state["profile_saved_banner"])
        if st.button("🎯 Proceed to Get Recommendations →", type="primary"):
            st.session_state.pop("profile_saved_banner", None)
            navigate_to("Get Recommendations")

    # Show currently active symbolic facts preview
    if current:
        facts_now = student_profile_to_facts(current, student_symbol="Student1")
        st.markdown('<div class="section-title">Current Working Memory Facts (Student1)</div>', unsafe_allow_html=True)
        st.code("\n".join(f.to_logic_str() for f in facts_now) or "No facts asserted yet.", language="prolog")
