"""
Automated Unit Tests for Forward Chaining, Conflict Resolution,
Skill Gap Analysis, Deduplication, and Dynamic SQLite KB Updates.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.inference_engine import InferenceEngine
from core.knowledge_representation import Fact, KnowledgeBase, student_profile_to_facts
from core.rule_engine import build_rule_from_dict
from database.db_manager import DatabaseManager


SEED_PATH = PROJECT_ROOT / "data" / "initial_knowledge.json"


def _load_seed_data():
    return json.loads(SEED_PATH.read_text(encoding="utf-8"))


class TestForwardChaining(unittest.TestCase):
    def setUp(self) -> None:
        self.seed = _load_seed_data()
        self.rules = [build_rule_from_dict(r) for r in self.seed["rules"]]
        self.catalog = {c["code"]: c for c in self.seed["catalog"]}
        self.engine = InferenceEngine(self.rules)

    def _kb_for_profile(self, profile: dict) -> KnowledgeBase:
        kb = KnowledgeBase()
        for f in self.seed["facts"]:
            kb.add_fact(Fact(f["predicate"], f["subject"], f["object"], source="knowledge_base"))
        for f in student_profile_to_facts(profile, student_symbol="Student1"):
            kb.add_fact(f)
        return kb

    def test_01_strong_python_and_statistics_ai_student(self) -> None:
        profile = {
            "skills": {"Python": "Advanced", "C++": "Intermediate"},
            "technical_knowledge": ["Statistics", "Mathematics", "Data Structures and Algorithms"],
            "interests": ["Artificial Intelligence", "Machine Learning"],
            "career_preferences": ["AI Engineer"],
        }
        result = self.engine.forward_chain(self._kb_for_profile(profile))
        specs = {f.object for f in result.recommendations_by_predicate("Recommend_Specialization")}
        careers = {f.object for f in result.recommendations_by_predicate("Recommend_Career")}
        langs = {f.object for f in result.recommendations_by_predicate("Recommend_Language")}
        foundations = {f.object for f in result.recommendations_by_predicate("Foundation_Ready")}

        self.assertIn("Quantitative_Python", foundations)
        self.assertIn("Artificial_Intelligence_and_ML", specs)
        self.assertIn("Data_Science", specs)
        self.assertIn("AI_Engineer", careers)
        self.assertIn("Researcher", careers)
        self.assertIn("Python", langs)
        # Ensure multi-hop chaining occurred (foundation derived before specialization)
        self.assertGreaterEqual(len(result.steps), 4)

    def test_02_web_development_student(self) -> None:
        profile = {
            "skills": {"JavaScript": "Advanced"},
            "technical_knowledge": ["Web Development"],
            "interests": ["Web Development", "UI/UX Design"],
            "career_preferences": ["Web Developer"],
        }
        result = self.engine.forward_chain(self._kb_for_profile(profile))
        specs = {f.object for f in result.recommendations_by_predicate("Recommend_Specialization")}
        careers = {f.object for f in result.recommendations_by_predicate("Recommend_Career")}
        self.assertIn("Web_Development", specs)
        self.assertIn("Human_Computer_Interaction", specs)
        self.assertIn("Web_Developer", careers)
        self.assertIn("UI_UX_Designer", careers)

    def test_03_cybersecurity_student(self) -> None:
        profile = {
            "skills": {"C": "Intermediate"},
            "technical_knowledge": ["Computer Networks", "Operating Systems"],
            "interests": ["Cybersecurity"],
            "career_preferences": ["Cybersecurity Analyst"],
        }
        result = self.engine.forward_chain(self._kb_for_profile(profile))
        foundations = {f.object for f in result.recommendations_by_predicate("Foundation_Ready")}
        specs = {f.object for f in result.recommendations_by_predicate("Recommend_Specialization")}
        careers = {f.object for f in result.recommendations_by_predicate("Recommend_Career")}

        self.assertIn("Network_Systems", foundations)
        self.assertIn("Low_Level_Systems", foundations)
        self.assertIn("Cybersecurity", specs)
        self.assertIn("Cybersecurity_Analyst", careers)

    def test_04_incomplete_prerequisites_and_skill_gap(self) -> None:
        profile = {
            "skills": {"Python": "Intermediate"},
            "technical_knowledge": [],  # Missing Statistics & Mathematics!
            "interests": ["Artificial Intelligence"],
            "career_preferences": ["AI Engineer"],
        }
        kb = self._kb_for_profile(profile)
        result = self.engine.forward_chain(kb)
        specs = {f.object for f in result.recommendations_by_predicate("Recommend_Specialization")}
        self.assertNotIn("Artificial_Intelligence_and_ML", specs)

        gap = self.engine.analyze_skill_gap(
            "Artificial_Intelligence_and_ML",
            self.catalog["Artificial_Intelligence_and_ML"],
            result.final_kb,
        )
        self.assertIn("Python", gap.existing_skills)
        self.assertIn("Statistics", gap.missing_skills)
        self.assertIn("Mathematics", gap.missing_skills)

    def test_05_multiple_interests_no_duplicates(self) -> None:
        profile = {
            "skills": {"Python": "Advanced", "Java": "Advanced", "JavaScript": "Intermediate", "SQL": "Intermediate"},
            "technical_knowledge": ["Statistics", "Mathematics", "Object-Oriented Programming", "Database Management Systems"],
            "interests": ["Artificial Intelligence", "Data Science", "Software Engineering", "Web Development"],
            "career_preferences": [],
        }
        result = self.engine.forward_chain(self._kb_for_profile(profile))
        spec_list = [f.object for f in result.recommendations_by_predicate("Recommend_Specialization")]
        # Verify zero duplicate conclusions exist in working memory
        self.assertEqual(len(spec_list), len(set(spec_list)))
        self.assertGreaterEqual(len(spec_list), 4)

    def test_06_insufficient_information(self) -> None:
        profile = {
            "skills": {"Python": "Not Familiar", "Java": "Not Familiar"},
            "technical_knowledge": [],
            "interests": [],
            "career_preferences": [],
        }
        result = self.engine.forward_chain(self._kb_for_profile(profile))
        self.assertEqual(len(result.derived_facts), 0)
        self.assertEqual(len(result.steps), 0)

    def test_07_dynamic_kb_update_affects_inference(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = Path(tmpdir) / "test_advisor.db"
            db = DatabaseManager(db_path=db_file, seed_if_empty=True)

            # Initially Rust doesn't trigger anything custom
            kb = db.load_domain_kb()
            kb.add_fact(Fact("Student_Knows", "Student1", "Rust", source="student_profile"))
            res_before = InferenceEngine(db.load_rules()).forward_chain(kb)
            specs_before = {f.object for f in res_before.recommendations_by_predicate("Recommend_Specialization")}
            self.assertNotIn("Systems_Programming", specs_before)

            # Admin adds a brand-new production rule into SQLite
            ok, msg = db.save_rule(
                rule_id="R99",
                name="Custom Systems Programming Rule",
                description="Rust unlocks Systems Programming",
                conclusion_predicate="Recommend_Specialization",
                conclusion_subject="?s",
                conclusion_object="Systems_Programming",
                priority=97,
                category="Specialization",
                explanation_template="Rust proficiency recommends Systems Programming.",
                conditions=[{"predicate": "Student_Knows", "subject": "?s", "object": "Rust", "label": "Knows Rust"}],
                enabled=True,
            )
            self.assertTrue(ok, msg)

            # Reload rules and confirm the new rule fires dynamically
            res_after = InferenceEngine(db.load_rules()).forward_chain(kb)
            specs_after = {f.object for f in res_after.recommendations_by_predicate("Recommend_Specialization")}
            self.assertIn("Systems_Programming", specs_after)


if __name__ == "__main__":
    unittest.main()
