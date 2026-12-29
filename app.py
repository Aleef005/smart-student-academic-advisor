"""
Smart Student Academic Advisor — Main Streamlit Application
=========================================================
Entry point connecting the SQLite DatabaseManager, custom CSS theme,
sidebar navigation, and all 10 interactive application modules.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Ensure project root is on sys.path regardless of working directory
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db_manager import DatabaseManager
from modules import (
    about,
    admin_panel,
    backward_chaining,
    dashboard,
    forward_chaining,
    knowledge_base,
    knowledge_graph,
    reasoning_simulator,
    recommendation,
    student_profile,
)
from modules.ui_helpers import LOGO_SVG


st.set_page_config(
    page_title="Smart Student Academic Advisor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


def load_css() -> None:
    css_path = PROJECT_ROOT / "assets" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


@st.cache_resource
def get_db() -> DatabaseManager:
    """Instantiate a single shared DatabaseManager (auto-initializes and seeds)."""
    return DatabaseManager()


PAGES = [
    ("Dashboard", "📊 Dashboard"),
    ("Student Profile", "👤 Student Profile"),
    ("Get Recommendations", "🎯 Get Recommendations"),
    ("Knowledge Base", "📚 Knowledge Base"),
    ("Knowledge Graph", "🕸️ Knowledge Graph"),
    ("Forward Chaining", "⚡ Forward Chaining"),
    ("Backward Chaining", "🔍 Backward Chaining"),
    ("Reasoning Simulator", "🧪 Reasoning Simulator"),
    ("Admin Panel", "⚙️ Admin Panel"),
    ("About Project", "ℹ️ About Project"),
]


def main() -> None:
    load_css()
    db = get_db()

    page_keys = [p[0] for p in PAGES]
    page_labels = {p[0]: p[1] for p in PAGES}

    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = "Dashboard"

    with st.sidebar:
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; gap:10px; padding:0.2rem 0 0.8rem 0;">
                <div>{LOGO_SVG}</div>
                <div>
                    <div style="font-weight:800; font-size:0.98rem; color:#FFFFFF; line-height:1.15;">
                        Smart Student<br/>Academic Advisor
                    </div>
                    <div style="font-size:0.7rem; color:#94A3B8; margin-top:2px;">
                        Rule-Based Expert System
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("---")

        current_idx = page_keys.index(st.session_state["nav_page"]) if st.session_state["nav_page"] in page_keys else 0
        selected_key = st.radio(
            "Navigation",
            options=page_keys,
            index=current_idx,
            format_func=lambda k: page_labels[k],
            label_visibility="visible",
        )
        if selected_key != st.session_state["nav_page"]:
            st.session_state["nav_page"] = selected_key
            st.rerun()

        st.markdown("---")
        stats = db.get_dashboard_stats()
        st.markdown(
            f"""
            <div style="font-size:0.76rem; color:#CBD5E1; line-height:1.7;">
                <b>Live Knowledge Base</b><br/>
                • Facts: <b>{stats['total_facts']}</b><br/>
                • Active Rules: <b>{stats['enabled_rules']}</b> / {stats['total_rules']}<br/>
                • Specializations: <b>{stats['specializations']}</b><br/>
                • Careers: <b>{stats['careers']}</b>
            </div>
            """,
            unsafe_allow_html=True,
        )

    page = st.session_state["nav_page"]
    if page == "Dashboard":
        dashboard.render(db)
    elif page == "Student Profile":
        student_profile.render(db)
    elif page == "Get Recommendations":
        recommendation.render(db)
    elif page == "Knowledge Base":
        knowledge_base.render(db)
    elif page == "Knowledge Graph":
        knowledge_graph.render(db)
    elif page == "Forward Chaining":
        forward_chaining.render(db)
    elif page == "Backward Chaining":
        backward_chaining.render(db)
    elif page == "Reasoning Simulator":
        reasoning_simulator.render(db)
    elif page == "Admin Panel":
        admin_panel.render(db)
    elif page == "About Project":
        about.render()


if __name__ == "__main__":
    main()
