"""
Explanation Facility
====================
Provides transparent HOW and WHY explanations for every inference conclusion,
matching classic expert system design so students and examiners can audit
exactly which facts and IF-THEN rules produced every recommendation.
"""

from __future__ import annotations

from typing import Dict, List

from core.inference_engine import (
    BackwardChainingResult,
    ForwardChainingResult,
    InferenceStep,
    ProofNode,
)
from core.knowledge_representation import Fact, humanize


def trace_derivation_chain(
    target_fact: Fact,
    result: ForwardChainingResult,
) -> List[InferenceStep]:
    """
    Reconstruct the ordered chain of inference steps (including multi-hop
    intermediate facts) responsible for deriving `target_fact`.
    """
    derived_by_key: Dict[tuple, InferenceStep] = {
        step.derived_fact.key(): step for step in result.steps
    }
    visited = set()
    chain: List[InferenceStep] = []

    def walk(fact_key: tuple) -> None:
        if fact_key in visited or fact_key not in derived_by_key:
            return
        visited.add(fact_key)
        step = derived_by_key[fact_key]
        for mf in step.matched_facts:
            walk(mf.key())
        chain.append(step)

    walk(target_fact.key())
    return chain


def explain_derived_fact(target_fact: Fact, result: ForwardChainingResult) -> str:
    """Produce a clear, human-readable HOW explanation for a recommendation."""
    chain = trace_derivation_chain(target_fact, result)
    if not chain:
        return f"{target_fact.to_readable()} is already present as a base fact."

    lines: List[str] = [
        f"CONCLUSION: {target_fact.to_readable()}",
        "",
        "REASONING TRACE:",
    ]
    fact_index = 1
    for step in chain:
        for mf in step.matched_facts:
            origin = "Base/Student Fact" if mf.source != "derived" else f"Derived by {mf.derived_by}"
            lines.append(f"  Fact {fact_index}: {mf.to_readable()}  [{origin}]")
            fact_index += 1
        lines.append(
            f"  Rule Activated: {step.selected_rule_id} — {step.selected_rule_name} "
            f"(Priority {step.rule_priority}, Conditions {step.rule_specificity})"
        )
        lines.append(f"  → Derived: {step.derived_fact.to_readable()}")
        if step.explanation:
            lines.append(f"  Justification: {step.explanation}")
        lines.append("")
    return "\n".join(lines).strip()


def format_proof_tree_text(node: ProofNode) -> List[str]:
    """Flatten a recursive Backward Chaining ProofNode tree into indented lines."""
    lines: List[str] = []
    indent = "  " * node.depth
    icon = "✓" if node.proven else "✗"
    if node.status == "FACT":
        lines.append(f"{indent}{icon} [FACT] {node.goal.to_readable()}")
    elif node.status == "RULE_PROVEN":
        lines.append(
            f"{indent}{icon} [RULE {node.rule_id}: {node.rule_name}] proves {node.goal.to_readable()}"
        )
    elif node.status == "RULE_FAILED":
        lines.append(
            f"{indent}{icon} [RULE {node.rule_id}: {node.rule_name}] incomplete for {node.goal.to_readable()}"
        )
    elif node.status == "CYCLE":
        lines.append(f"{indent}↺ [CYCLE] {node.goal.to_readable()}")
    else:
        lines.append(f"{indent}{icon} [MISSING] {node.goal.to_readable()}")

    for child in node.children:
        lines.extend(format_proof_tree_text(child))
    return lines


def summarize_backward_result(bw_result: BackwardChainingResult) -> str:
    """Create a complete academic explanation summary for a Backward Chaining query."""
    verdict = "TRUE (Goal Established)" if bw_result.proven else "FALSE (Goal Not Established)"
    lines = [
        f"GOAL: {bw_result.goal.to_readable()}",
        f"VERDICT: {verdict}",
        "",
    ]
    if bw_result.rules_used:
        lines.append(f"Rules Satisfied: {', '.join(bw_result.rules_used)}")
    if bw_result.supporting_facts:
        lines.append("Supporting Facts Verified:")
        for f in bw_result.supporting_facts:
            lines.append(f"  ✓ {f.to_readable()}")
    if not bw_result.proven and bw_result.missing_facts:
        lines.append("Missing Prerequisite Facts:")
        for f in bw_result.missing_facts:
            lines.append(f"  ✗ {f.to_readable()}")
    lines.append("")
    lines.append("Proof Tree:")
    lines.extend(format_proof_tree_text(bw_result.proof_tree))
    return "\n".join(lines)


def build_why_explanation(condition_label: str, rule_id: str, goal_name: str) -> str:
    """Classic expert-system WHY explanation answering why the system checks a fact."""
    return (
        f"Checking '{condition_label}' because rule {rule_id} requires it to conclude "
        f"{humanize(goal_name)}."
    )
