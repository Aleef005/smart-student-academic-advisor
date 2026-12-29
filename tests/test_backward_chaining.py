"""
Automated Unit Tests for Backward Chaining Goal Verification,
Recursive Proof Trees, Cycle Detection, and Dynamic SQLite KB Updates.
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
from core.rule_engine import Condition, Rule, build_rule_from_dict
from database.db_manager import DatabaseManager


SEED_PATH = PROJECT_ROOT / "data" / "initial_knowledge.json"


class TestBackwardChaining(unittest.TestCase):
    def setUp(self) -> None:
        self.seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
        self.rules = [build_rule_from_dict(r) for r in self.seed["rules"]]
        self.engine = InferenceEngine(self.rules)

    def _kb_for_profile(self, profile: dict) -> KnowledgeBase:
        kb = KnowledgeBase()
        for f in self.seed["facts"]:
            kb.add_fact(Fact(f["predicate"], f["subject"], f["object"], source="knowledge_base"))
        for f in student_profile_to_facts(profile, student_symbol="Student1"):
            kb.add_fact(f)
        return kb

    def test_01_prove_ai_specialization_multi_hop(self) -> None:
        profile = {
            "skills": {"Python": "Advanced"},
            "technical_knowledge": ["Statistics"],
            "interests": ["Artificial Intelligence"],
        }
        goal = Fact("Recommend_Specialization", "Student1", "Artificial_Intelligence_and_ML")
        bw = self.engine.backward_chain(goal, self._kb_for_profile(profile))
        self.assertTrue(bw.proven)
        self.assertIn("R01", bw.rules_used)  # Quantitative Python foundation
        self.assertIn("R09", bw.rules_used)  # AI & ML specialization

    def test_02_prove_ai_engineer_career_three_hop(self) -> None:
        profile = {
            "skills": {"Python": "Advanced"},
            "technical_knowledge": ["Statistics"],
            "interests": ["Artificial Intelligence"],
        }
        goal = Fact("Recommend_Career", "Student1", "AI_Engineer")
        bw = self.engine.backward_chain(goal, self._kb_for_profile(profile))
        self.assertTrue(bw.proven)
        self.assertIn("R26", bw.rules_used)

    def test_03_fail_when_prerequisite_missing(self) -> None:
        profile = {
            "skills": {"Python": "Intermediate"},
            "technical_knowledge": [],  # Missing Statistics & Mathematics
            "interests": ["Artificial Intelligence"],
        }
        goal = Fact("Recommend_Specialization", "Student1", "Artificial_Intelligence_and_ML")
        bw = self.engine.backward_chain(goal, self._kb_for_profile(profile))
        self.assertFalse(bw.proven)
        missing_objs = {f.object for f in bw.missing_facts}
        self.assertIn("Statistics", missing_objs)

    def test_04_direct_fact_base_case(self) -> None:
        kb = KnowledgeBase([Fact("Student_Knows", "Student1", "Python")])
        goal = Fact("Student_Knows", "Student1", "Python")
        bw = self.engine.backward_chain(goal, kb)
        self.assertTrue(bw.proven)
        self.assertEqual(bw.proof_tree.status, "FACT")
        self.assertEqual(len(bw.rules_used), 0)

    def test_05_cycle_detection_terminates_safely(self) -> None:
        cyclic_rules = [
            Rule(
                rule_id="C1",
                name="A implies B",
                conditions=[Condition("P", "?s", "A")],
                conclusion=Fact("P", "?s", "B"),
                priority=50,
            ),
            Rule(
                rule_id="C2",
                name="B implies A",
                conditions=[Condition("P", "?s", "B")],
                conclusion=Fact("P", "?s", "A"),
                priority=50,
            ),
        ]
        engine = InferenceEngine(cyclic_rules)
        goal = Fact("P", "Student1", "A")
        bw = engine.backward_chain(goal, KnowledgeBase())
        self.assertFalse(bw.proven)
        self.assertTrue(any("CYCLE" in line for line in bw.steps_log))

    def test_06_dynamic_rule_update_changes_goal_verdict(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db = DatabaseManager(db_path=Path(tmpdir) / "bw_test.db", seed_if_empty=True)
            kb = db.load_domain_kb()
            kb.add_fact(Fact("Student_Knows", "Student1", "Python", source="student_profile"))
            kb.add_fact(Fact("Student_Tech", "Student1", "Statistics", source="student_profile"))
            kb.add_fact(Fact("Student_Interested", "Student1", "Artificial_Intelligence", source="student_profile"))

            goal = Fact("Recommend_Specialization", "Student1", "Artificial_Intelligence_and_ML")
            bw_before = InferenceEngine(db.load_rules()).backward_chain(goal, kb)
            self.assertTrue(bw_before.proven)

            # Disable AI rules in SQLite
            db.toggle_rule_enabled("R09", False)
            db.toggle_rule_enabled("R10", False)
            db.toggle_rule_enabled("R11", False)
            bw_after = InferenceEngine(db.load_rules()).backward_chain(goal, kb)
            self.assertFalse(bw_after.proven)


if __name__ == "__main__":
    unittest.main()
