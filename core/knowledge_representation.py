"""
Knowledge Representation Layer
==============================
Provides structured symbolic representations for:
1. Fact-Based Representation (predicate(subject, object))
2. Semantic Network Triples (source --[relation]--> target)
3. First-Order Logic (FOL) Statements (∀, ∃, →, ∧, ¬)
4. Normalization utilities converting student profiles into ground facts
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple


# Canonical symbol mappings so UI labels align precisely with symbolic KB tokens.
TECH_TO_SYMBOL: Dict[str, str] = {
    "Data Structures and Algorithms": "Data_Structures_and_Algorithms",
    "Database Management Systems": "Database_Management",
    "Object-Oriented Programming": "Object_Oriented_Programming",
    "Statistics": "Statistics",
    "Mathematics": "Mathematics",
    "Computer Networks": "Computer_Networks",
    "Operating Systems": "Operating_Systems",
    "Web Development": "Web_Development_Fundamentals",
}

INTEREST_TO_SYMBOL: Dict[str, str] = {
    "Artificial Intelligence": "Artificial_Intelligence",
    "Machine Learning": "Machine_Learning",
    "Web Development": "Web_Development",
    "Mobile App Development": "Mobile_App_Development",
    "Cybersecurity": "Cybersecurity",
    "Data Science": "Data_Science",
    "Software Engineering": "Software_Engineering",
    "Robotics": "Robotics",
    "Game Development": "Game_Development",
    "UI/UX Design": "UI_UX_Design",
}

CAREER_TO_SYMBOL: Dict[str, str] = {
    "Software Developer": "Software_Developer",
    "AI Engineer": "AI_Engineer",
    "Data Scientist": "Data_Scientist",
    "Web Developer": "Web_Developer",
    "Cybersecurity Analyst": "Cybersecurity_Analyst",
    "Database Administrator": "Database_Administrator",
    "UI/UX Designer": "UI_UX_Designer",
    "Researcher": "Researcher",
}

SYMBOL_DISPLAY_OVERRIDES: Dict[str, str] = {
    "Artificial_Intelligence_and_ML": "Artificial Intelligence and Machine Learning",
    "Human_Computer_Interaction": "Human-Computer Interaction (UI/UX)",
    "UI_UX_Designer": "UI/UX Designer",
    "UI_UX_Design": "UI/UX Design",
    "Object_Oriented_Programming": "Object-Oriented Programming",
    "Data_Structures_and_Algorithms": "Data Structures and Algorithms",
    "Web_Development_Fundamentals": "Web Development Fundamentals",
    "AI_Engineer": "AI Engineer",
    "C++": "C++",
    "SQL": "SQL",
    "DBMS": "DBMS",
}


def humanize(symbol: str) -> str:
    """Convert symbolic token (e.g. 'AI_and_ML') into clean display text."""
    if not symbol:
        return ""
    if symbol in SYMBOL_DISPLAY_OVERRIDES:
        return SYMBOL_DISPLAY_OVERRIDES[symbol]
    return symbol.replace("_", " ")


def normalize_symbol(text: str) -> str:
    """Normalize free-form text into a consistent symbolic identifier."""
    cleaned = text.strip().replace("/", "_").replace("-", "_").replace(" ", "_")
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return cleaned


def is_variable(token: str) -> bool:
    """Return True if a term is a logic variable (prefixed with '?')."""
    return isinstance(token, str) and token.startswith("?")


@dataclass(frozen=True)
class Fact:
    """
    Represents a ground logical fact as a predicate triple:
        Predicate(Subject, Object)
    Example:
        Fact("Student_Knows", "Student1", "Python")
        -> "Student_Knows(Student1, Python)"
    """

    predicate: str
    subject: str
    object: str
    category: str = "General"
    subject_type: str = "Concept"
    object_type: str = "Concept"
    description: str = ""
    source: str = "knowledge_base"  # 'knowledge_base' | 'student_profile' | 'derived'
    derived_by: Optional[str] = None

    def key(self) -> Tuple[str, str, str]:
        """Canonical deduplication key ignoring metadata."""
        return (self.predicate, self.subject, self.object)

    def to_logic_str(self) -> str:
        """Render fact in classical First-Order Logic predicate notation."""
        return f"{self.predicate}({self.subject}, {self.object})"

    def to_readable(self) -> str:
        """Render fact in plain academic English for explanations."""
        subj = humanize(self.subject)
        obj = humanize(self.object)
        templates = {
            "Student_Knows": f"{subj} knows {obj}",
            "Student_Skill_Beginner": f"{subj} has beginner familiarity with {obj}",
            "Student_Tech": f"{subj} has technical knowledge of {obj}",
            "Student_Interested": f"{subj} is interested in {obj}",
            "Student_Goal": f"{subj} has career goal {obj}",
            "Student_Completed": f"{subj} completed course {obj}",
            "Foundation_Ready": f"{subj} achieved the {obj} foundation",
            "Recommend_Specialization": f"Recommend specialization {obj} for {subj}",
            "Recommend_Career": f"Recommend career path {obj} for {subj}",
            "Recommend_Language": f"Recommend programming language {obj} for {subj}",
            "Recommend_Subject": f"Recommend academic subject {obj} for {subj}",
            "Used_For": f"{subj} is used for {obj}",
            "Requires": f"{subj} requires {obj}",
            "Belongs_To": f"{subj} belongs to {obj}",
            "Career_Path": f"{subj} leads to career {obj}",
            "Related_To": f"{subj} is related to {obj}",
        }
        return templates.get(self.predicate, f"{humanize(self.predicate)}: {subj} → {obj}")


@dataclass(frozen=True)
class SemanticEdge:
    """Directed labeled edge in a Semantic Network / Knowledge Graph."""

    source: str
    relation: str
    target: str
    source_type: str = "Concept"
    target_type: str = "Concept"
    description: str = ""


@dataclass(frozen=True)
class FOLStatement:
    """Demonstrative First-Order Logic axiom with quantifiers and explanation."""

    title: str
    formula: str
    english: str
    explanation: str
    category: str = "General"


def unify_term(pattern: str, value: str, bindings: Dict[str, str]) -> Optional[Dict[str, str]]:
    """
    Attempt to unify a pattern term (which may be a variable like '?s')
    with a concrete ground value under existing variable bindings.
    Returns updated bindings dict if successful, or None on conflict.
    """
    if is_variable(pattern):
        if pattern in bindings:
            return bindings if bindings[pattern] == value else None
        updated = dict(bindings)
        updated[pattern] = value
        return updated
    return bindings if pattern == value else None


def substitute_fact(fact_template: Fact, bindings: Dict[str, str]) -> Fact:
    """Instantiate a template fact containing variables using resolved bindings."""
    return Fact(
        predicate=fact_template.predicate,
        subject=bindings.get(fact_template.subject, fact_template.subject),
        object=bindings.get(fact_template.object, fact_template.object),
        category=fact_template.category,
        subject_type=fact_template.subject_type,
        object_type=fact_template.object_type,
        description=fact_template.description,
        source=fact_template.source,
        derived_by=fact_template.derived_by,
    )


class KnowledgeBase:
    """
    In-memory Working Memory + Domain Knowledge Base.
    Stores facts indexed by canonical (predicate, subject, object) key so
    duplicates are automatically prevented during inference.
    """

    def __init__(self, facts: Optional[Iterable[Fact]] = None) -> None:
        self._facts: Dict[Tuple[str, str, str], Fact] = {}
        if facts:
            for fact in facts:
                self.add_fact(fact)

    def add_fact(self, fact: Fact) -> bool:
        """Add fact if absent. Returns True if newly added, False if duplicate."""
        k = fact.key()
        if k in self._facts:
            return False
        self._facts[k] = fact
        return True

    def remove_fact(self, predicate: str, subject: str, obj: str) -> bool:
        """Remove a fact by its canonical triple."""
        return self._facts.pop((predicate, subject, obj), None) is not None

    def contains(self, fact: Fact) -> bool:
        """Return True if an equivalent canonical triple exists."""
        return fact.key() in self._facts

    def get_fact(self, predicate: str, subject: str, obj: str) -> Optional[Fact]:
        return self._facts.get((predicate, subject, obj))

    def all_facts(self) -> List[Fact]:
        return list(self._facts.values())

    def facts_by_source(self, source: str) -> List[Fact]:
        return [f for f in self._facts.values() if f.source == source]

    def facts_by_predicate(self, predicate: str) -> List[Fact]:
        return [f for f in self._facts.values() if f.predicate == predicate]

    def query(
        self,
        predicate: Optional[str] = None,
        subject: Optional[str] = None,
        obj: Optional[str] = None,
    ) -> List[Fact]:
        """Query facts matching literal constraints (None or '?var' acts as wildcard)."""
        results: List[Fact] = []
        for f in self._facts.values():
            if predicate and not is_variable(predicate) and f.predicate != predicate:
                continue
            if subject and not is_variable(subject) and f.subject != subject:
                continue
            if obj and not is_variable(obj) and f.object != obj:
                continue
            results.append(f)
        return results

    def to_semantic_edges(self) -> List[SemanticEdge]:
        """Export relational domain facts as Semantic Network edges."""
        semantic_predicates = {
            "Used_For",
            "Requires",
            "Belongs_To",
            "Career_Path",
            "Related_To",
            "Recommend_Specialization",
            "Recommend_Career",
            "Foundation_Ready",
        }
        edges: List[SemanticEdge] = []
        for f in self._facts.values():
            if f.predicate in semantic_predicates:
                edges.append(
                    SemanticEdge(
                        source=f.subject,
                        relation=f.predicate,
                        target=f.object,
                        source_type=f.subject_type or "Concept",
                        target_type=f.object_type or "Concept",
                        description=f.description or f.to_readable(),
                    )
                )
        return edges

    def clone(self) -> "KnowledgeBase":
        """Create an isolated copy of working memory for simulation or chaining."""
        return KnowledgeBase(self._facts.values())

    def __len__(self) -> int:
        return len(self._facts)


def student_profile_to_facts(profile: dict, student_symbol: str = "Student1") -> List[Fact]:
    """
    Convert a validated student profile dictionary into symbolic ground facts
    consumed by the rule-based inference engine.

    Proficiency semantics:
      - 'Intermediate' or 'Advanced' -> Student_Knows(s, lang)
      - 'Beginner'                   -> Student_Skill_Beginner(s, lang)
      - 'Not Familiar'               -> no knowledge fact asserted (closed-world assumption)
    """
    facts: List[Fact] = []
    seen: Set[Tuple[str, str, str]] = set()

    def push(predicate: str, obj: str, category: str, desc: str) -> None:
        key = (predicate, student_symbol, obj)
        if obj and key not in seen:
            seen.add(key)
            facts.append(
                Fact(
                    predicate=predicate,
                    subject=student_symbol,
                    object=obj,
                    category=category,
                    subject_type="Student",
                    object_type=category,
                    description=desc,
                    source="student_profile",
                )
            )

    # Programming languages
    skills: Dict[str, str] = profile.get("skills", {})
    for lang, level in skills.items():
        lang_sym = lang.strip()
        if level in ("Intermediate", "Advanced"):
            push("Student_Knows", lang_sym, "Language", f"Proficiency: {level}")
        elif level == "Beginner":
            push("Student_Skill_Beginner", lang_sym, "Language", "Proficiency: Beginner")

    # Technical knowledge
    for tech in profile.get("technical_knowledge", []):
        sym = TECH_TO_SYMBOL.get(tech, normalize_symbol(tech))
        push("Student_Tech", sym, "Skill", f"Has knowledge of {tech}")

    # Personal interests
    for interest in profile.get("interests", []):
        sym = INTEREST_TO_SYMBOL.get(interest, normalize_symbol(interest))
        push("Student_Interested", sym, "Interest", f"Interested in {interest}")

    # Career preferences
    for career in profile.get("career_preferences", []):
        sym = CAREER_TO_SYMBOL.get(career, normalize_symbol(career))
        push("Student_Goal", sym, "Career", f"Career preference: {career}")

    # Completed courses
    for course in profile.get("completed_courses", []):
        sym = normalize_symbol(course)
        push("Student_Completed", sym, "Course", f"Completed course: {course}")

    return facts
