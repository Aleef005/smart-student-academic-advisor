"""Shared UI helpers, constants, and SVG branding for Streamlit modules."""

from __future__ import annotations

import html
from typing import Dict, List, Tuple

import streamlit as st

from core.knowledge_representation import (
    KnowledgeBase,
    humanize,
    student_profile_to_facts,
)
from database.db_manager import DatabaseManager


PROGRAMMING_LANGUAGES: List[str] = ["C", "C++", "Java", "Python", "JavaScript", "SQL"]
PROFICIENCY_LEVELS: List[str] = ["Not Familiar", "Beginner", "Intermediate", "Advanced"]
TECHNICAL_KNOWLEDGE_OPTIONS: List[str] = [
    "Data Structures and Algorithms",
    "Database Management Systems",
    "Object-Oriented Programming",
    "Statistics",
    "Mathematics",
    "Computer Networks",
    "Operating Systems",
    "Web Development",
]
INTEREST_OPTIONS: List[str] = [
    "Artificial Intelligence",
    "Machine Learning",
    "Web Development",
    "Mobile App Development",
    "Cybersecurity",
    "Data Science",
    "Software Engineering",
    "Robotics",
    "Game Development",
    "UI/UX Design",
]
CAREER_OPTIONS: List[str] = [
    "Software Developer",
    "AI Engineer",
    "Data Scientist",
    "Web Developer",
    "Cybersecurity Analyst",
    "Database Administrator",
    "UI/UX Designer",
    "Researcher",
]
DEPARTMENT_OPTIONS: List[str] = [
    "Computer Science & Engineering",
    "Software Engineering",
    "Information Technology",
    "Data Science & AI",
    "Electrical & Electronic Engineering",
    "Computer Applications",
    "Other",
]
YEAR_OPTIONS: List[str] = ["1st Year", "2nd Year", "3rd Year", "4th Year", "Graduate"]
COURSE_OPTIONS: List[str] = [
    "Introduction to Programming",
    "Data Structures",
    "Algorithms",
    "Object-Oriented Programming",
    "Database Management",
    "Statistics",
    "Linear Algebra",
    "Calculus",
    "Discrete Mathematics",
    "Computer Networks",
    "Operating Systems",
    "Software Engineering",
    "Web Programming",
    "Artificial Intelligence",
    "Machine Learning",
    "C Programming",
    "Information Security",
]

LOGO_SVG = """
<svg width="46" height="46" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="64" height="64" rx="16" fill="url(#grad_logo)"/>
  <path d="M32 14L12 24L32 34L52 24L32 14Z" fill="#FFFFFF" fill-opacity="0.95"/>
  <path d="M20 29V40C20 44 25.5 48 32 48C38.5 48 44 44 44 40V29L32 35L20 29Z" fill="#93C5FD" fill-opacity="0.92"/>
  <circle cx="50" cy="39" r="3.5" fill="#5EEAD4"/>
  <path d="M50 25V36" stroke="#5EEAD4" stroke-width="2.5" stroke-linecap="round"/>
  <defs>
    <linearGradient id="grad_logo" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
      <stop stop-color="#2563EB"/>
      <stop offset="1" stop-color="#0D9488"/>
    </linearGradient>
  </defs>
</svg>
"""


def render_hero(title: str, subtitle: str, badge: str = "Knowledge-Based Expert System") -> None:
    st.markdown(
        f"""
        <div class="advisor-hero">
            <div style="display:flex; align-items:center; gap:16px;">
                <div style="flex-shrink:0;">{LOGO_SVG}</div>
                <div>
                    <div class="hero-badge">{html.escape(badge)}</div>
                    <h1>{html.escape(title)}</h1>
                </div>
            </div>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_rule_html(rule_id: str, conditions_str: str, conclusion_str: str) -> str:
    return (
        f'<div class="rule-box">'
        f'<span class="rule-id">[{html.escape(rule_id)}]</span> '
        f'<span class="rule-kw">IF</span> {html.escape(conditions_str)} '
        f'<span class="rule-then">THEN</span> {html.escape(conclusion_str)}'
        f"</div>"
    )


def render_pills(items: List[str], variant: str = "blue") -> str:
    if not items:
        return '<span class="pill pill-slate">None</span>'
    return "".join(f'<span class="pill pill-{variant}">{html.escape(i)}</span>' for i in items)


def navigate_to(page_name: str) -> None:
    st.session_state["nav_page"] = page_name
    st.rerun()


def get_active_student_and_kb(
    db: DatabaseManager,
    include_domain_facts: bool = True,
) -> Tuple[dict, KnowledgeBase]:
    """
    Return the currently active student profile (from session state or first saved sample)
    and a KnowledgeBase populated with both domain facts (optional) and student facts.
    """
    profile = st.session_state.get("active_student")
    if not profile:
        students = db.list_students()
        if students:
            profile = students[0]
            st.session_state["active_student"] = profile
        else:
            profile = {
                "student_id": None,
                "student_code": "STU-GUEST",
                "name": "Guest Student",
                "department": "Computer Science & Engineering",
                "academic_year": "2nd Year",
                "cgpa": None,
                "completed_courses": [],
                "skills": {lang: "Not Familiar" for lang in PROGRAMMING_LANGUAGES},
                "technical_knowledge": [],
                "interests": [],
                "career_preferences": [],
            }

    kb = db.load_domain_kb() if include_domain_facts else KnowledgeBase()
    for fact in student_profile_to_facts(profile, student_symbol="Student1"):
        kb.add_fact(fact)
    return profile, kb


def format_student_facts_summary(profile: dict) -> str:
    """Compact one-line summary of the active student profile."""
    name = profile.get("name") or profile.get("student_code") or "Student"
    dept = profile.get("department", "")
    year = profile.get("academic_year", "")
    known = [k for k, v in profile.get("skills", {}).items() if v in ("Intermediate", "Advanced")]
    known_str = ", ".join(known) if known else "None yet"
    return f"{name} • {dept} ({year}) • Proficient Languages: {known_str}"


def build_rule_condition_str(rule_dict: Dict) -> str:
    parts = []
    for c in rule_dict.get("conditions", []):
        prefix = "¬" if c.get("negated") else ""
        parts.append(f"{prefix}{c['predicate']}({c['subject']}, {c['object']})")
    return " AND ".join(parts)


def pretty_conclusion(pred: str, obj: str) -> str:
    prefix_map = {
        "Recommend_Specialization": "Specialization",
        "Recommend_Career": "Career",
        "Recommend_Language": "Language",
        "Recommend_Subject": "Subject",
        "Foundation_Ready": "Foundation",
    }
    return f"{prefix_map.get(pred, humanize(pred))}: {humanize(obj)}"
