"""
SQLite Database Manager
=======================
Handles schema creation, automatic seeding from initial_knowledge.json,
and full CRUD operations for Students, Knowledge Facts, Production Rules,
Academic Catalog, Recommendations, and Reasoning History.

Every Admin Panel mutation writes directly to SQLite and is immediately
visible to subsequent Forward and Backward Chaining executions.
"""

from __future__ import annotations

from contextlib import contextmanager
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

from core.knowledge_representation import FOLStatement, Fact, KnowledgeBase
from core.rule_engine import Rule, build_rule_from_dict


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "database" / "advisor.db"
SCHEMA_PATH = PROJECT_ROOT / "database" / "schema.sql"
SEED_PATH = PROJECT_ROOT / "data" / "initial_knowledge.json"


class DatabaseManager:
    """Thread-safe SQLite manager with foreign keys enforced."""

    def __init__(
        self,
        db_path: Optional[Path | str] = None,
        seed_if_empty: bool = True,
    ) -> None:
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()
        if seed_if_empty and self._is_kb_empty():
            self.seed_from_json(SEED_PATH)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema_sql)

    def _is_kb_empty(self) -> bool:
        with self._connect() as conn:
            facts_count = conn.execute("SELECT COUNT(*) FROM Knowledge_Facts").fetchone()[0]
            rules_count = conn.execute("SELECT COUNT(*) FROM Production_Rules").fetchone()[0]
            return facts_count == 0 and rules_count == 0

    def seed_from_json(self, json_path: Path | str = SEED_PATH, overwrite: bool = False) -> None:
        """Populate database from initial_knowledge.json."""
        data = json.loads(Path(json_path).read_text(encoding="utf-8"))
        with self._connect() as conn:
            if overwrite:
                conn.executescript(
                    """
                    DELETE FROM Rule_Conditions;
                    DELETE FROM Production_Rules;
                    DELETE FROM Knowledge_Facts;
                    DELETE FROM Academic_Catalog;
                    DELETE FROM FOL_Statements;
                    """
                )

            # Facts
            for f in data.get("facts", []):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO Knowledge_Facts
                        (predicate, subject, object, category, subject_type, object_type, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f["predicate"],
                        f["subject"],
                        f["object"],
                        f.get("category", "General"),
                        f.get("subject_type", "Concept"),
                        f.get("object_type", "Concept"),
                        f.get("description", ""),
                    ),
                )

            # Production Rules & Conditions
            for r in data.get("rules", []):
                conc = r["conclusion"]
                conn.execute(
                    """
                    INSERT OR IGNORE INTO Production_Rules
                        (rule_id, name, description, conclusion_predicate, conclusion_subject,
                         conclusion_object, priority, category, explanation_template, enabled)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        r["rule_id"],
                        r["name"],
                        r.get("description", ""),
                        conc["predicate"],
                        conc["subject"],
                        conc["object"],
                        int(r.get("priority", 50)),
                        r.get("category", "Specialization"),
                        r.get("explanation_template", ""),
                        1 if r.get("enabled", True) else 0,
                    ),
                )
                existing_conds = conn.execute(
                    "SELECT COUNT(*) FROM Rule_Conditions WHERE rule_id = ?", (r["rule_id"],)
                ).fetchone()[0]
                if existing_conds == 0:
                    for c in r.get("conditions", []):
                        conn.execute(
                            """
                            INSERT INTO Rule_Conditions
                                (rule_id, predicate, subject, object, negated, label)
                            VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                r["rule_id"],
                                c["predicate"],
                                c["subject"],
                                c["object"],
                                1 if c.get("negated", False) else 0,
                                c.get("label", ""),
                            ),
                        )

            # First-Order Logic statements
            for st in data.get("fol_statements", []):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO FOL_Statements (title, formula, english, explanation, category)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        st["title"],
                        st["formula"],
                        st["english"],
                        st.get("explanation", ""),
                        st.get("category", "General"),
                    ),
                )

            # Academic Catalog
            for item in data.get("catalog", []):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO Academic_Catalog
                        (item_type, code, name, summary, required_languages, required_skills,
                         recommended_subjects, prerequisites, relevant_interests, learning_path)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["item_type"],
                        item["code"],
                        item["name"],
                        item.get("summary", ""),
                        json.dumps(item.get("required_languages", [])),
                        json.dumps(item.get("required_skills", [])),
                        json.dumps(item.get("recommended_subjects", [])),
                        json.dumps(item.get("prerequisites", [])),
                        json.dumps(item.get("relevant_interests", [])),
                        json.dumps(item.get("learning_path", [])),
                    ),
                )

            # Sample students (only inserted if table is empty to preserve user profiles)
            student_count = conn.execute("SELECT COUNT(*) FROM Students").fetchone()[0]
            if student_count == 0:
                for stu in data.get("sample_students", []):
                    self._upsert_student_on_conn(conn, stu)

    def reset_knowledge_base(self) -> None:
        """Restore facts, rules, catalog, and FOL axioms to initial seed data."""
        self.seed_from_json(SEED_PATH, overwrite=True)

    # ------------------------------------------------------------------
    # STATISTICS
    # ------------------------------------------------------------------
    def get_dashboard_stats(self) -> Dict[str, int]:
        with self._connect() as conn:
            return {
                "total_facts": conn.execute("SELECT COUNT(*) FROM Knowledge_Facts").fetchone()[0],
                "total_rules": conn.execute("SELECT COUNT(*) FROM Production_Rules").fetchone()[0],
                "enabled_rules": conn.execute(
                    "SELECT COUNT(*) FROM Production_Rules WHERE enabled = 1"
                ).fetchone()[0],
                "specializations": conn.execute(
                    "SELECT COUNT(*) FROM Academic_Catalog WHERE item_type = 'Specialization'"
                ).fetchone()[0],
                "careers": conn.execute(
                    "SELECT COUNT(*) FROM Academic_Catalog WHERE item_type = 'Career'"
                ).fetchone()[0],
                "students": conn.execute("SELECT COUNT(*) FROM Students").fetchone()[0],
                "recommendations": conn.execute("SELECT COUNT(*) FROM Recommendations").fetchone()[0],
                "reasoning_runs": conn.execute("SELECT COUNT(*) FROM Reasoning_History").fetchone()[0],
                "fol_count": conn.execute("SELECT COUNT(*) FROM FOL_Statements").fetchone()[0],
            }

    # ------------------------------------------------------------------
    # KNOWLEDGE FACTS CRUD
    # ------------------------------------------------------------------
    def list_facts(self, category: Optional[str] = None, search: str = "") -> List[Dict[str, Any]]:
        query = "SELECT * FROM Knowledge_Facts WHERE 1=1"
        params: List[Any] = []
        if category and category != "All":
            query += " AND category = ?"
            params.append(category)
        if search.strip():
            like = f"%{search.strip()}%"
            query += " AND (predicate LIKE ? OR subject LIKE ? OR object LIKE ? OR description LIKE ?)"
            params.extend([like, like, like, like])
        query += " ORDER BY category, predicate, subject, object"
        with self._connect() as conn:
            return [dict(row) for row in conn.execute(query, params).fetchall()]

    def load_domain_kb(self) -> KnowledgeBase:
        """Load all persisted domain facts into an in-memory KnowledgeBase."""
        kb = KnowledgeBase()
        for row in self.list_facts():
            kb.add_fact(
                Fact(
                    predicate=row["predicate"],
                    subject=row["subject"],
                    object=row["object"],
                    category=row["category"],
                    subject_type=row.get("subject_type") or "Concept",
                    object_type=row.get("object_type") or "Concept",
                    description=row.get("description") or "",
                    source="knowledge_base",
                )
            )
        return kb

    def add_fact(
        self,
        predicate: str,
        subject: str,
        obj: str,
        category: str = "General",
        subject_type: str = "Concept",
        object_type: str = "Concept",
        description: str = "",
    ) -> Tuple[bool, str]:
        if not predicate.strip() or not subject.strip() or not obj.strip():
            return False, "Predicate, Subject, and Object are all required."
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO Knowledge_Facts
                        (predicate, subject, object, category, subject_type, object_type, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        predicate.strip(),
                        subject.strip(),
                        obj.strip(),
                        category.strip() or "General",
                        subject_type.strip() or "Concept",
                        object_type.strip() or "Concept",
                        description.strip(),
                    ),
                )
            return True, "Fact added successfully."
        except sqlite3.IntegrityError:
            return False, "An identical fact triple already exists."

    def update_fact(
        self,
        fact_id: int,
        predicate: str,
        subject: str,
        obj: str,
        category: str,
        subject_type: str = "Concept",
        object_type: str = "Concept",
        description: str = "",
    ) -> Tuple[bool, str]:
        if not predicate.strip() or not subject.strip() or not obj.strip():
            return False, "Predicate, Subject, and Object cannot be empty."
        try:
            with self._connect() as conn:
                cur = conn.execute(
                    """
                    UPDATE Knowledge_Facts
                    SET predicate=?, subject=?, object=?, category=?,
                        subject_type=?, object_type=?, description=?
                    WHERE fact_id=?
                    """,
                    (
                        predicate.strip(),
                        subject.strip(),
                        obj.strip(),
                        category.strip() or "General",
                        subject_type.strip() or "Concept",
                        object_type.strip() or "Concept",
                        description.strip(),
                        fact_id,
                    ),
                )
                if cur.rowcount == 0:
                    return False, "Fact not found."
            return True, "Fact updated successfully."
        except sqlite3.IntegrityError:
            return False, "Another fact with the exact same triple already exists."

    def delete_fact(self, fact_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM Knowledge_Facts WHERE fact_id=?", (fact_id,))
            return cur.rowcount > 0

    def list_fact_categories(self) -> List[str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT DISTINCT category FROM Knowledge_Facts ORDER BY category").fetchall()
            return [r[0] for r in rows]

    # ------------------------------------------------------------------
    # PRODUCTION RULES CRUD
    # ------------------------------------------------------------------
    def list_rule_dicts(self, category: Optional[str] = None, enabled_only: bool = False) -> List[Dict[str, Any]]:
        query = "SELECT * FROM Production_Rules WHERE 1=1"
        params: List[Any] = []
        if category and category != "All":
            query += " AND category = ?"
            params.append(category)
        if enabled_only:
            query += " AND enabled = 1"
        query += " ORDER BY priority DESC, rule_id ASC"
        with self._connect() as conn:
            rules = [dict(r) for r in conn.execute(query, params).fetchall()]
            for rule in rules:
                conds = conn.execute(
                    """
                    SELECT condition_id, predicate, subject, object, negated, label
                    FROM Rule_Conditions WHERE rule_id = ? ORDER BY condition_id
                    """,
                    (rule["rule_id"],),
                ).fetchall()
                rule["conditions"] = [dict(c) for c in conds]
                rule["conclusion"] = {
                    "predicate": rule["conclusion_predicate"],
                    "subject": rule["conclusion_subject"],
                    "object": rule["conclusion_object"],
                }
            return rules

    def load_rules(self, enabled_only: bool = True) -> List[Rule]:
        return [build_rule_from_dict(rd) for rd in self.list_rule_dicts(enabled_only=enabled_only)]

    def save_rule(
        self,
        rule_id: str,
        name: str,
        description: str,
        conclusion_predicate: str,
        conclusion_subject: str,
        conclusion_object: str,
        priority: int,
        category: str,
        explanation_template: str,
        conditions: List[Dict[str, Any]],
        enabled: bool = True,
        is_update: bool = False,
    ) -> Tuple[bool, str]:
        if not rule_id.strip() or not name.strip():
            return False, "Rule ID and Rule Name are required."
        if not conclusion_predicate.strip() or not conclusion_object.strip():
            return False, "Conclusion predicate and object are required."
        if not conditions:
            return False, "At least one IF condition is required."

        try:
            with self._connect() as conn:
                if is_update:
                    cur = conn.execute(
                        """
                        UPDATE Production_Rules
                        SET name=?, description=?, conclusion_predicate=?, conclusion_subject=?,
                            conclusion_object=?, priority=?, category=?, explanation_template=?,
                            enabled=?, updated_at=CURRENT_TIMESTAMP
                        WHERE rule_id=?
                        """,
                        (
                            name.strip(),
                            description.strip(),
                            conclusion_predicate.strip(),
                            conclusion_subject.strip() or "?s",
                            conclusion_object.strip(),
                            int(priority),
                            category.strip() or "Specialization",
                            explanation_template.strip(),
                            1 if enabled else 0,
                            rule_id.strip(),
                        ),
                    )
                    if cur.rowcount == 0:
                        return False, f"Rule {rule_id} not found."
                    conn.execute("DELETE FROM Rule_Conditions WHERE rule_id=?", (rule_id.strip(),))
                else:
                    conn.execute(
                        """
                        INSERT INTO Production_Rules
                            (rule_id, name, description, conclusion_predicate, conclusion_subject,
                             conclusion_object, priority, category, explanation_template, enabled)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            rule_id.strip(),
                            name.strip(),
                            description.strip(),
                            conclusion_predicate.strip(),
                            conclusion_subject.strip() or "?s",
                            conclusion_object.strip(),
                            int(priority),
                            category.strip() or "Specialization",
                            explanation_template.strip(),
                            1 if enabled else 0,
                        ),
                    )
                for c in conditions:
                    conn.execute(
                        """
                        INSERT INTO Rule_Conditions (rule_id, predicate, subject, object, negated, label)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            rule_id.strip(),
                            c["predicate"].strip(),
                            (c.get("subject") or "?s").strip(),
                            c["object"].strip(),
                            1 if c.get("negated", False) else 0,
                            (c.get("label") or "").strip(),
                        ),
                    )
            return True, f"Rule {rule_id.strip()} {'updated' if is_update else 'created'} successfully."
        except sqlite3.IntegrityError:
            return False, f"Rule ID '{rule_id.strip()}' already exists."

    def delete_rule(self, rule_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM Production_Rules WHERE rule_id=?", (rule_id,))
            return cur.rowcount > 0

    def toggle_rule_enabled(self, rule_id: str, enabled: bool) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE Production_Rules SET enabled=?, updated_at=CURRENT_TIMESTAMP WHERE rule_id=?",
                (1 if enabled else 0, rule_id),
            )
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # ACADEMIC CATALOG (Specializations & Careers)
    # ------------------------------------------------------------------
    def list_catalog(self, item_type: Optional[str] = None) -> List[Dict[str, Any]]:
        query = "SELECT * FROM Academic_Catalog WHERE 1=1"
        params: List[Any] = []
        if item_type and item_type != "All":
            query += " AND item_type = ?"
            params.append(item_type)
        query += " ORDER BY item_type, name"
        with self._connect() as conn:
            items: List[Dict[str, Any]] = []
            for row in conn.execute(query, params).fetchall():
                d = dict(row)
                for field_name in (
                    "required_languages",
                    "required_skills",
                    "recommended_subjects",
                    "prerequisites",
                    "relevant_interests",
                    "learning_path",
                ):
                    d[field_name] = json.loads(d.get(field_name) or "[]")
                items.append(d)
            return items

    def get_catalog_map(self) -> Dict[str, Dict[str, Any]]:
        return {item["code"]: item for item in self.list_catalog()}

    def upsert_catalog_item(self, item: Dict[str, Any]) -> Tuple[bool, str]:
        code = (item.get("code") or "").strip()
        name = (item.get("name") or "").strip()
        item_type = (item.get("item_type") or "Specialization").strip()
        if not code or not name:
            return False, "Code and Name are required."
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO Academic_Catalog
                    (item_type, code, name, summary, required_languages, required_skills,
                     recommended_subjects, prerequisites, relevant_interests, learning_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(code) DO UPDATE SET
                    item_type=excluded.item_type,
                    name=excluded.name,
                    summary=excluded.summary,
                    required_languages=excluded.required_languages,
                    required_skills=excluded.required_skills,
                    recommended_subjects=excluded.recommended_subjects,
                    prerequisites=excluded.prerequisites,
                    relevant_interests=excluded.relevant_interests,
                    learning_path=excluded.learning_path,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (
                    item_type,
                    code,
                    name,
                    item.get("summary", "").strip(),
                    json.dumps(item.get("required_languages", [])),
                    json.dumps(item.get("required_skills", [])),
                    json.dumps(item.get("recommended_subjects", [])),
                    json.dumps(item.get("prerequisites", [])),
                    json.dumps(item.get("relevant_interests", [])),
                    json.dumps(item.get("learning_path", [])),
                ),
            )
        return True, f"{item_type} '{name}' saved."

    def delete_catalog_item(self, code: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM Academic_Catalog WHERE code=?", (code,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # FIRST-ORDER LOGIC STATEMENTS
    # ------------------------------------------------------------------
    def list_fol_statements(self) -> List[FOLStatement]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM FOL_Statements ORDER BY category, fol_id").fetchall()
            return [
                FOLStatement(
                    title=r["title"],
                    formula=r["formula"],
                    english=r["english"],
                    explanation=r["explanation"],
                    category=r["category"],
                )
                for r in rows
            ]

    # ------------------------------------------------------------------
    # STUDENTS CRUD
    # ------------------------------------------------------------------
    def _upsert_student_on_conn(self, conn: sqlite3.Connection, profile: Dict[str, Any]) -> int:
        code = profile["student_code"].strip()
        conn.execute(
            """
            INSERT INTO Students
                (student_code, name, department, academic_year, cgpa,
                 completed_courses, technical_knowledge, career_preferences)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_code) DO UPDATE SET
                name=excluded.name,
                department=excluded.department,
                academic_year=excluded.academic_year,
                cgpa=excluded.cgpa,
                completed_courses=excluded.completed_courses,
                technical_knowledge=excluded.technical_knowledge,
                career_preferences=excluded.career_preferences,
                updated_at=CURRENT_TIMESTAMP
            """,
            (
                code,
                (profile.get("name") or "Anonymous Student").strip(),
                profile["department"].strip(),
                profile["academic_year"].strip(),
                profile.get("cgpa"),
                json.dumps(profile.get("completed_courses", [])),
                json.dumps(profile.get("technical_knowledge", [])),
                json.dumps(profile.get("career_preferences", [])),
            ),
        )
        sid = conn.execute("SELECT student_id FROM Students WHERE student_code=?", (code,)).fetchone()[0]
        conn.execute("DELETE FROM Student_Skills WHERE student_id=?", (sid,))
        for skill_name, level in profile.get("skills", {}).items():
            conn.execute(
                "INSERT INTO Student_Skills (student_id, skill_name, proficiency_level) VALUES (?, ?, ?)",
                (sid, skill_name, level),
            )
        conn.execute("DELETE FROM Student_Interests WHERE student_id=?", (sid,))
        for interest in profile.get("interests", []):
            conn.execute(
                "INSERT OR IGNORE INTO Student_Interests (student_id, interest_name) VALUES (?, ?)",
                (sid, interest),
            )
        return sid

    def save_student(self, profile: Dict[str, Any]) -> int:
        with self._connect() as conn:
            return self._upsert_student_on_conn(conn, profile)

    def list_students(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM Students ORDER BY updated_at DESC, student_id DESC").fetchall()
            students: List[Dict[str, Any]] = []
            for row in rows:
                s = dict(row)
                sid = s["student_id"]
                s["completed_courses"] = json.loads(s.get("completed_courses") or "[]")
                s["technical_knowledge"] = json.loads(s.get("technical_knowledge") or "[]")
                s["career_preferences"] = json.loads(s.get("career_preferences") or "[]")
                skills_rows = conn.execute(
                    "SELECT skill_name, proficiency_level FROM Student_Skills WHERE student_id=?",
                    (sid,),
                ).fetchall()
                s["skills"] = {sr["skill_name"]: sr["proficiency_level"] for sr in skills_rows}
                int_rows = conn.execute(
                    "SELECT interest_name FROM Student_Interests WHERE student_id=?", (sid,)
                ).fetchall()
                s["interests"] = [ir["interest_name"] for ir in int_rows]
                students.append(s)
            return students

    # ------------------------------------------------------------------
    # RECOMMENDATIONS & REASONING HISTORY
    # ------------------------------------------------------------------
    def log_recommendation(
        self,
        student_id: Optional[int],
        student_label: str,
        rec_type: str,
        recommended_item: str,
        compatibility_score: float,
        matched_conditions: List[str],
        missing_conditions: List[str],
        triggered_rules: List[str],
        explanation: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO Recommendations
                    (student_id, student_label, recommendation_type, recommended_item,
                     compatibility_score, matched_conditions, missing_conditions,
                     triggered_rules, explanation)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    student_id,
                    student_label,
                    rec_type,
                    recommended_item,
                    float(compatibility_score),
                    json.dumps(matched_conditions),
                    json.dumps(missing_conditions),
                    json.dumps(triggered_rules),
                    explanation,
                ),
            )

    def get_recent_recommendations(self, limit: int = 12) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM Recommendations ORDER BY created_at DESC, recommendation_id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            out: List[Dict[str, Any]] = []
            for r in rows:
                d = dict(r)
                for col in ("matched_conditions", "missing_conditions", "triggered_rules"):
                    d[col] = json.loads(d.get(col) or "[]")
                out.append(d)
            return out

    def log_reasoning_run(
        self,
        student_id: Optional[int],
        student_label: str,
        algorithm: str,
        goal: str,
        result: str,
        rules_fired_count: int,
        derived_facts_count: int,
        trace_payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO Reasoning_History
                    (student_id, student_label, algorithm, goal, result,
                     rules_fired_count, derived_facts_count, trace_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    student_id,
                    student_label,
                    algorithm,
                    goal,
                    result,
                    int(rules_fired_count),
                    int(derived_facts_count),
                    json.dumps(trace_payload or {}),
                ),
            )

    def get_reasoning_history(self, limit: int = 25) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM Reasoning_History ORDER BY created_at DESC, history_id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]
