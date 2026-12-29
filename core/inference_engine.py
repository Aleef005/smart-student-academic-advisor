"""
Inference Engine
================
Implements genuine symbolic reasoning algorithms:
1. Forward Chaining (data-driven fixpoint iteration with conflict resolution)
2. Backward Chaining (goal-driven recursive proof search with cycle detection)
3. Skill Gap Analysis derived from Knowledge Base prerequisites
4. Aggregated Recommendation Generation (never hardcoded outside rules)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from core.knowledge_representation import (
    Fact,
    KnowledgeBase,
    humanize,
    normalize_symbol,
    unify_term,
)
from core.rule_engine import (
    Rule,
    RuleEvaluation,
    RuleMatch,
    evaluate_rule_partial,
    match_rule,
    resolve_conflict,
)


@dataclass
class InferenceStep:
    """One atomic step executed by the Forward Chaining inference loop."""

    step_number: int
    conflict_set_ids: List[str]
    selected_rule_id: str
    selected_rule_name: str
    resolution_reason: str
    bindings: Dict[str, str]
    matched_facts: List[Fact]
    derived_fact: Fact
    working_memory_size: int
    rule_priority: int
    rule_specificity: int
    explanation: str


@dataclass
class ForwardChainingResult:
    """Complete outcome and audit trace of a Forward Chaining execution."""

    initial_facts: List[Fact]
    derived_facts: List[Fact]
    final_kb: KnowledgeBase
    steps: List[InferenceStep]
    triggered_rule_ids: List[str]
    strategy: str
    halted_reason: str

    def recommendations_by_predicate(self, predicate: str) -> List[Fact]:
        return self.final_kb.facts_by_predicate(predicate)


@dataclass
class ProofNode:
    """Recursive AND/OR node inside a Backward Chaining proof tree."""

    goal: Fact
    proven: bool
    status: str  # 'FACT' | 'RULE_PROVEN' | 'RULE_FAILED' | 'NO_RULE' | 'CYCLE'
    rule_id: Optional[str] = None
    rule_name: Optional[str] = None
    children: List["ProofNode"] = field(default_factory=list)
    message: str = ""
    depth: int = 0


@dataclass
class BackwardChainingResult:
    """Outcome of testing a specific goal via recursive Backward Chaining."""

    goal: Fact
    proven: bool
    proof_tree: ProofNode
    steps_log: List[str]
    rules_used: List[str]
    supporting_facts: List[Fact]
    missing_facts: List[Fact]


@dataclass
class SkillGapReport:
    """Prerequisite gap analysis computed against KB catalog + student facts."""

    specialization_code: str
    specialization_name: str
    existing_skills: List[str]
    missing_skills: List[str]
    learning_path: List[str]


class InferenceEngine:
    """
    Core Knowledge-Based Expert System Inference Engine.
    Decoupled from the database and UI so it can be unit tested directly.
    """

    def __init__(self, rules: List[Rule]) -> None:
        self.rules: List[Rule] = [r for r in rules if r.enabled]

    # ------------------------------------------------------------------
    # 1. FORWARD CHAINING (Data-Driven)
    # ------------------------------------------------------------------
    def forward_chain(
        self,
        initial_kb: KnowledgeBase,
        conflict_strategy: str = "Priority + Specificity",
        max_iterations: int = 100,
    ) -> ForwardChainingResult:
        """
        Execute Forward Chaining:
          1. Copy initial facts into Working Memory.
          2. Match all enabled production rules against Working Memory.
          3. Filter out activations whose conclusion already exists (no duplicates).
          4. If conflict set is non-empty, pick ONE winner using Conflict Resolution.
          5. Assert derived conclusion into Working Memory and log step.
          6. Repeat until fixpoint (no new conclusions can be derived).
        """
        working_memory = initial_kb.clone()
        initial_facts = list(initial_kb.all_facts())
        derived_facts: List[Fact] = []
        steps: List[InferenceStep] = []
        triggered_rule_ids: List[str] = []
        fired_keys: Set[Tuple[str, Tuple[str, str, str]]] = set()

        halted_reason = "Fixpoint reached: no more rules can derive new facts."

        for step_num in range(1, max_iterations + 1):
            # Step 2-3: Build conflict set of novel activations
            conflict_set: List[RuleMatch] = []
            for rule in self.rules:
                for m in match_rule(rule, working_memory):
                    signature = (rule.rule_id, m.derived_fact.key())
                    if signature in fired_keys:
                        continue
                    if working_memory.contains(m.derived_fact):
                        # Already derived via a higher-priority rule; avoid duplicate conclusions
                        continue
                    conflict_set.append(m)

            if not conflict_set:
                break

            # Step 4: Conflict resolution
            winner, reason = resolve_conflict(conflict_set, strategy=conflict_strategy)
            fired_keys.add((winner.rule.rule_id, winner.derived_fact.key()))

            # Step 5: Assert new conclusion into working memory
            added = working_memory.add_fact(winner.derived_fact)
            if not added:
                continue

            derived_facts.append(winner.derived_fact)
            if winner.rule.rule_id not in triggered_rule_ids:
                triggered_rule_ids.append(winner.rule.rule_id)

            step = InferenceStep(
                step_number=step_num,
                conflict_set_ids=sorted({m.rule.rule_id for m in conflict_set}),
                selected_rule_id=winner.rule.rule_id,
                selected_rule_name=winner.rule.name,
                resolution_reason=reason,
                bindings=winner.bindings,
                matched_facts=winner.matched_facts,
                derived_fact=winner.derived_fact,
                working_memory_size=len(working_memory),
                rule_priority=winner.rule.priority,
                rule_specificity=winner.rule.specificity(),
                explanation=winner.rule.explanation_template or winner.rule.description,
            )
            steps.append(step)
        else:
            halted_reason = f"Safety cap reached ({max_iterations} iterations)."

        return ForwardChainingResult(
            initial_facts=initial_facts,
            derived_facts=derived_facts,
            final_kb=working_memory,
            steps=steps,
            triggered_rule_ids=triggered_rule_ids,
            strategy=conflict_strategy,
            halted_reason=halted_reason,
        )

    # ------------------------------------------------------------------
    # 2. BACKWARD CHAINING (Goal-Driven Recursive Verification)
    # ------------------------------------------------------------------
    def backward_chain(
        self,
        goal: Fact,
        kb: KnowledgeBase,
    ) -> BackwardChainingResult:
        """
        Verify whether `goal` can be logically established from `kb` and rules.
        Recursively explores supporting sub-goals and detects cycles.
        """
        steps_log: List[str] = []
        rules_used: List[str] = []
        supporting_facts: List[Fact] = []
        missing_facts: List[Fact] = []

        def record_unique(bucket: List[Fact], item: Fact) -> None:
            if all(existing.key() != item.key() for existing in bucket):
                bucket.append(item)

        def prove(current_goal: Fact, visited: Set[Tuple[str, str, str]], depth: int) -> ProofNode:
            indent = "  " * depth
            gkey = current_goal.key()

            # Base case 1: Cycle guard
            if gkey in visited:
                msg = f"Cycle detected while attempting to prove {current_goal.to_logic_str()}."
                steps_log.append(f"{indent}↺ [CYCLE] {msg}")
                return ProofNode(
                    goal=current_goal,
                    proven=False,
                    status="CYCLE",
                    message=msg,
                    depth=depth,
                )

            # Base case 2: Goal already exists as a known fact
            existing = kb.get_fact(current_goal.predicate, current_goal.subject, current_goal.object)
            if existing is not None:
                msg = f"Known fact verified: {existing.to_readable()}."
                steps_log.append(f"{indent}✓ [FACT] {existing.to_logic_str()}")
                record_unique(supporting_facts, existing)
                return ProofNode(
                    goal=current_goal,
                    proven=True,
                    status="FACT",
                    message=msg,
                    depth=depth,
                )

            steps_log.append(f"{indent}? [GOAL] Trying to prove {current_goal.to_logic_str()}")

            # Find all candidate rules whose conclusion unifies with current_goal
            matching_rules: List[Tuple[Rule, Dict[str, str]]] = []
            for rule in self.rules:
                if rule.conclusion.predicate != current_goal.predicate:
                    continue
                b1 = unify_term(rule.conclusion.subject, current_goal.subject, {})
                if b1 is None:
                    continue
                b2 = unify_term(rule.conclusion.object, current_goal.object, b1)
                if b2 is None:
                    continue
                matching_rules.append((rule, b2))

            if not matching_rules:
                msg = f"Missing required fact: {current_goal.to_readable()} (no supporting rule found)."
                steps_log.append(f"{indent}✗ [MISSING] {current_goal.to_logic_str()}")
                record_unique(missing_facts, current_goal)
                return ProofNode(
                    goal=current_goal,
                    proven=False,
                    status="NO_RULE",
                    message=msg,
                    depth=depth,
                )

            # Sort candidate rules by priority desc, specificity desc
            matching_rules.sort(key=lambda pair: (-pair[0].priority, -pair[0].specificity(), pair[0].rule_id))

            next_visited = set(visited)
            next_visited.add(gkey)

            best_failed_node: Optional[ProofNode] = None
            best_failed_score = -1

            for rule, bindings in matching_rules:
                steps_log.append(
                    f"{indent}→ [TRY {rule.rule_id}] {rule.name} (priority={rule.priority})"
                )
                child_nodes: List[ProofNode] = []
                all_proven = True
                proven_count = 0

                for cond in rule.conditions:
                    sub_subj = bindings.get(cond.subject, cond.subject)
                    sub_obj = bindings.get(cond.object, cond.object)
                    sub_goal = Fact(
                        predicate=cond.predicate,
                        subject=sub_subj,
                        object=sub_obj,
                        source="subgoal",
                    )

                    if cond.negated:
                        neg_node = prove(sub_goal, next_visited, depth + 1)
                        inv_proven = not neg_node.proven
                        child_nodes.append(
                            ProofNode(
                                goal=sub_goal,
                                proven=inv_proven,
                                status="FACT" if inv_proven else "RULE_FAILED",
                                message=(
                                    f"Negated condition holds: NOT {sub_goal.to_readable()}."
                                    if inv_proven
                                    else f"Negated condition failed: {sub_goal.to_readable()} is true."
                                ),
                                depth=depth + 1,
                            )
                        )
                        if inv_proven:
                            proven_count += 1
                        else:
                            all_proven = False
                    else:
                        child_node = prove(sub_goal, next_visited, depth + 1)
                        child_nodes.append(child_node)
                        if child_node.proven:
                            proven_count += 1
                        else:
                            all_proven = False

                if all_proven:
                    if rule.rule_id not in rules_used:
                        rules_used.append(rule.rule_id)
                    msg = f"Goal proven via {rule.rule_id} ({rule.name})."
                    steps_log.append(f"{indent}✓ [PROVEN] {current_goal.to_logic_str()} via {rule.rule_id}")
                    return ProofNode(
                        goal=current_goal,
                        proven=True,
                        status="RULE_PROVEN",
                        rule_id=rule.rule_id,
                        rule_name=rule.name,
                        children=child_nodes,
                        message=msg,
                        depth=depth,
                    )

                # Track closest partial attempt so the explanation is informative
                if proven_count > best_failed_score:
                    best_failed_score = proven_count
                    best_failed_node = ProofNode(
                        goal=current_goal,
                        proven=False,
                        status="RULE_FAILED",
                        rule_id=rule.rule_id,
                        rule_name=rule.name,
                        children=child_nodes,
                        message=f"Rule {rule.rule_id} ({rule.name}) could not satisfy all conditions ({proven_count}/{len(rule.conditions)} proven).",
                        depth=depth,
                    )

            steps_log.append(f"{indent}✗ [FAILED] Could not prove {current_goal.to_logic_str()}")
            return best_failed_node or ProofNode(
                goal=current_goal,
                proven=False,
                status="RULE_FAILED",
                message=f"No rule could prove {current_goal.to_readable()}.",
                depth=depth,
            )

        tree = prove(goal, set(), 0)
        return BackwardChainingResult(
            goal=goal,
            proven=tree.proven,
            proof_tree=tree,
            steps_log=steps_log,
            rules_used=rules_used,
            supporting_facts=supporting_facts,
            missing_facts=missing_facts,
        )

    # ------------------------------------------------------------------
    # 3. RULE-BASED COMPATIBILITY SCORING (All Specialization Rules)
    # ------------------------------------------------------------------
    def score_rules_by_predicate(
        self,
        kb: KnowledgeBase,
        conclusion_predicate: str,
        student_symbol: str = "Student1",
    ) -> List[RuleEvaluation]:
        """
        Evaluate every rule producing `conclusion_predicate` against working memory
        and return deduplicated best-scoring entry per target item.
        """
        best_per_item: Dict[str, RuleEvaluation] = {}
        for rule in self.rules:
            if rule.conclusion.predicate != conclusion_predicate:
                continue
            ev = evaluate_rule_partial(rule, kb, student_symbol=student_symbol)
            existing = best_per_item.get(ev.target_item)
            if (
                existing is None
                or (ev.satisfied and not existing.satisfied)
                or (ev.satisfied == existing.satisfied and ev.compatibility_score > existing.compatibility_score)
                or (
                    ev.satisfied == existing.satisfied
                    and ev.compatibility_score == existing.compatibility_score
                    and ev.rule.priority > existing.rule.priority
                )
            ):
                best_per_item[ev.target_item] = ev

        ranked = list(best_per_item.values())
        ranked.sort(
            key=lambda e: (not e.satisfied, -e.compatibility_score, -e.rule.priority, e.target_item)
        )
        return ranked

    # ------------------------------------------------------------------
    # 4. SKILL GAP ANALYSIS (Derived from KB Facts + Catalog Metadata)
    # ------------------------------------------------------------------
    def analyze_skill_gap(
        self,
        spec_code: str,
        catalog_entry: dict,
        kb: KnowledgeBase,
        student_symbol: str = "Student1",
    ) -> SkillGapReport:
        """
        Compare student facts against prerequisites stored in the knowledge base
        for `spec_code` to identify existing skills, missing prerequisites, and
        a recommended learning sequence.
        """
        existing_symbols: Set[str] = set()
        for pred in ("Student_Knows", "Student_Tech"):
            for f in kb.query(predicate=pred, subject=student_symbol):
                existing_symbols.add(f.object.lower())
                existing_symbols.add(humanize(f.object).lower())

        # Collect prerequisites from both catalog and KB Requires(spec, x) facts
        prereq_names: List[str] = list(catalog_entry.get("prerequisites", []))
        for req_fact in kb.query(predicate="Requires", subject=spec_code):
            readable = humanize(req_fact.object)
            if readable.lower() not in {p.lower() for p in prereq_names}:
                prereq_names.append(readable)

        # Normalize aliases so 'Web Development' matches 'Web_Development_Fundamentals'
        aliases = {
            "web development": "web development fundamentals",
            "database management systems": "database management",
            "dbms": "database management",
            "oop": "object-oriented programming",
            "dsa": "data structures and algorithms",
        }

        def has_skill(name: str) -> bool:
            low = name.lower().replace("_", " ")
            candidates = {low, normalize_symbol(name).lower()}
            if low in aliases:
                candidates.add(aliases[low])
            for k, v in aliases.items():
                if v == low:
                    candidates.add(k)
            return any(c in existing_symbols for c in candidates)

        existing_skills: List[str] = []
        missing_skills: List[str] = []
        for p in prereq_names:
            if has_skill(p):
                existing_skills.append(p)
            else:
                missing_skills.append(p)

        learning_path = list(catalog_entry.get("learning_path", []))
        if not learning_path and missing_skills:
            learning_path = [f"Study and practice {m}." for m in missing_skills]
            learning_path.append(f"Build a capstone project in {catalog_entry.get('name', humanize(spec_code))}.")

        return SkillGapReport(
            specialization_code=spec_code,
            specialization_name=catalog_entry.get("name", humanize(spec_code)),
            existing_skills=existing_skills,
            missing_skills=missing_skills,
            learning_path=learning_path,
        )
