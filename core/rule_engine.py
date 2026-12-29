"""
Production Rule Engine
======================
Defines IF-THEN production rules, condition matching with variable binding,
conflict resolution strategies, and transparent rule-based compatibility scoring.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from core.knowledge_representation import (
    Fact,
    KnowledgeBase,
    humanize,
    substitute_fact,
    unify_term,
)


@dataclass(frozen=True)
class Condition:
    """A single antecedent clause inside an IF-THEN production rule."""

    predicate: str
    subject: str
    object: str
    negated: bool = False
    label: str = ""

    def display_text(self) -> str:
        prefix = "NOT " if self.negated else ""
        if self.label:
            return f"{prefix}{self.label}"
        return f"{prefix}{self.predicate}({self.subject}, {self.object})"

    def to_logic_str(self) -> str:
        prefix = "¬" if self.negated else ""
        return f"{prefix}{self.predicate}({self.subject}, {self.object})"


@dataclass
class Rule:
    """
    Production rule of the form:
        IF C1 AND C2 AND ... AND Cn THEN Conclusion
    """

    rule_id: str
    name: str
    conditions: List[Condition]
    conclusion: Fact
    priority: int = 50
    category: str = "Specialization"
    description: str = ""
    explanation_template: str = ""
    enabled: bool = True

    def specificity(self) -> int:
        """Number of antecedent clauses (used in conflict resolution)."""
        return len(self.conditions)

    def to_if_then_str(self) -> str:
        conds = " AND ".join(c.to_logic_str() for c in self.conditions)
        return f"[{self.rule_id}] IF {conds} THEN {self.conclusion.to_logic_str()}"


@dataclass
class RuleMatch:
    """Represents a satisfied rule activation (candidate inside conflict set)."""

    rule: Rule
    bindings: Dict[str, str]
    matched_facts: List[Fact]
    derived_fact: Fact


@dataclass
class RuleEvaluation:
    """Partial or complete rule evaluation for compatibility scoring."""

    rule: Rule
    target_item: str
    category: str
    satisfied: bool
    matched_conditions: List[str]
    missing_conditions: List[str]
    matched_facts: List[Fact]
    compatibility_score: float  # Rule-based score (0-100), NOT a statistical probability


def match_rule(rule: Rule, kb: KnowledgeBase) -> List[RuleMatch]:
    """
    Find all variable bindings under which `rule`'s conditions hold in `kb`.
    Handles both positive clauses and negated clauses (closed-world negation).
    """
    if not rule.enabled or not rule.conditions:
        return []

    positive_conds = [c for c in rule.conditions if not c.negated]
    negative_conds = [c for c in rule.conditions if c.negated]

    # Backtracking search across positive clauses to collect consistent bindings
    solutions: List[Tuple[Dict[str, str], List[Fact]]] = [({}, [])]

    for cond in positive_conds:
        next_solutions: List[Tuple[Dict[str, str], List[Fact]]] = []
        candidates = kb.query(predicate=cond.predicate)
        for bindings, used_facts in solutions:
            for fact in candidates:
                b1 = unify_term(cond.subject, fact.subject, bindings)
                if b1 is None:
                    continue
                b2 = unify_term(cond.object, fact.object, b1)
                if b2 is None:
                    continue
                next_solutions.append((b2, used_facts + [fact]))
        solutions = next_solutions
        if not solutions:
            return []

    # Verify negated conditions under each candidate binding
    matches: List[RuleMatch] = []
    for bindings, used_facts in solutions:
        neg_failed = False
        for ncond in negative_conds:
            subj = bindings.get(ncond.subject, ncond.subject)
            obj = bindings.get(ncond.object, ncond.object)
            if kb.query(predicate=ncond.predicate, subject=subj, obj=obj):
                neg_failed = True
                break
        if neg_failed:
            continue

        derived = substitute_fact(rule.conclusion, bindings)
        derived = Fact(
            predicate=derived.predicate,
            subject=derived.subject,
            object=derived.object,
            category=rule.category,
            subject_type="Student" if derived.predicate.startswith(("Recommend_", "Foundation_")) else "Concept",
            object_type=rule.category,
            description=rule.explanation_template or rule.description,
            source="derived",
            derived_by=rule.rule_id,
        )
        matches.append(
            RuleMatch(
                rule=rule,
                bindings=bindings,
                matched_facts=used_facts,
                derived_fact=derived,
            )
        )
    return matches


def resolve_conflict(
    candidates: List[RuleMatch],
    strategy: str = "Priority + Specificity",
) -> Tuple[RuleMatch, str]:
    """
    Conflict resolution when multiple production rules are simultaneously satisfied.
    Strategies:
      - 'Priority + Specificity': Priority desc -> Condition count desc -> Rule ID asc
      - 'Specificity First': Condition count desc -> Priority desc -> Rule ID asc
      - 'Rule Order': Rule ID asc
    Returns (selected_match, human_readable_reason).
    """
    if not candidates:
        raise ValueError("Cannot resolve conflict on an empty candidate list.")

    if strategy == "Specificity First":
        ranked = sorted(
            candidates,
            key=lambda m: (-m.rule.specificity(), -m.rule.priority, m.rule.rule_id),
        )
        chosen = ranked[0]
        reason = (
            f"Selected {chosen.rule.rule_id} via Specificity First "
            f"(conditions={chosen.rule.specificity()}, priority={chosen.rule.priority}) "
            f"from {len(candidates)} conflict-set candidate(s)."
        )
    elif strategy == "Rule Order":
        ranked = sorted(candidates, key=lambda m: m.rule.rule_id)
        chosen = ranked[0]
        reason = (
            f"Selected {chosen.rule.rule_id} via Rule Order "
            f"from {len(candidates)} conflict-set candidate(s)."
        )
    else:
        ranked = sorted(
            candidates,
            key=lambda m: (-m.rule.priority, -m.rule.specificity(), m.rule.rule_id),
        )
        chosen = ranked[0]
        reason = (
            f"Selected {chosen.rule.rule_id} via Priority + Specificity "
            f"(priority={chosen.rule.priority}, conditions={chosen.rule.specificity()}) "
            f"from {len(candidates)} conflict-set candidate(s)."
        )
    return chosen, reason


def evaluate_rule_partial(
    rule: Rule,
    kb: KnowledgeBase,
    student_symbol: str = "Student1",
) -> RuleEvaluation:
    """
    Evaluate how closely working memory matches a rule's antecedents.
    Produces a transparent Rule-Based Compatibility Score (NOT a probability).
    """
    matched_labels: List[str] = []
    missing_labels: List[str] = []
    matched_facts: List[Fact] = []

    for cond in rule.conditions:
        subj = student_symbol if cond.subject == "?s" else cond.subject
        found = kb.query(predicate=cond.predicate, subject=subj, obj=cond.object)
        if cond.negated:
            if not found:
                matched_labels.append(cond.display_text())
            else:
                missing_labels.append(cond.display_text())
        else:
            if found:
                matched_labels.append(cond.display_text())
                matched_facts.append(found[0])
            else:
                missing_labels.append(cond.display_text())

    total = len(rule.conditions)
    raw_ratio = (len(matched_labels) / total) if total > 0 else 0.0
    score = round(raw_ratio * 100.0, 1)

    return RuleEvaluation(
        rule=rule,
        target_item=rule.conclusion.object,
        category=rule.conclusion.predicate,
        satisfied=(len(missing_labels) == 0 and total > 0),
        matched_conditions=matched_labels,
        missing_conditions=missing_labels,
        matched_facts=matched_facts,
        compatibility_score=score,
    )


def build_rule_from_dict(data: dict) -> Rule:
    """Construct a typed Rule object from JSON or SQLite row dictionary."""
    conditions = [
        Condition(
            predicate=c["predicate"],
            subject=c["subject"],
            object=c["object"],
            negated=bool(c.get("negated", False)),
            label=c.get("label", ""),
        )
        for c in data.get("conditions", [])
    ]
    conc = data.get("conclusion")
    if isinstance(conc, dict):
        c_pred = conc["predicate"]
        c_subj = conc["subject"]
        c_obj = conc["object"]
    else:
        c_pred = data["conclusion_predicate"]
        c_subj = data["conclusion_subject"]
        c_obj = data["conclusion_object"]

    conclusion = Fact(
        predicate=c_pred,
        subject=c_subj,
        object=c_obj,
        category=data.get("category", "Specialization"),
        source="derived",
        derived_by=data["rule_id"],
    )
    return Rule(
        rule_id=data["rule_id"],
        name=data["name"],
        conditions=conditions,
        conclusion=conclusion,
        priority=int(data.get("priority", 50)),
        category=data.get("category", "Specialization"),
        description=data.get("description", ""),
        explanation_template=data.get("explanation_template", ""),
        enabled=bool(data.get("enabled", True)),
    )


def format_recommendation_label(eval_item: RuleEvaluation) -> str:
    return humanize(eval_item.target_item)
