"""Shared builders for Phase 3 tests (not a test module)."""

from __future__ import annotations

from typing import Any

SUBJECT = "Data Structures"
TOPIC = "How does a binary search tree maintain order?"


def valid_in_scope_payload(
    *,
    subject: str = SUBJECT,
    topic: str = TOPIC,
) -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "subject": subject,
        "original_topic": topic,
        "interpreted_topic": "Binary search tree ordering invariants",
        "scope_status": "in_scope",
        "scope_notes": "The topic is central to Data Structures.",
        "topic_summary": "A BST keeps keys ordered so each comparison discards one subtree.",
        "academic_scope": "Ordering invariants, search, insertion, and traversal basics.",
        "learning_objectives": [
            "Explain the BST ordering invariant.",
            "Trace a search in a BST.",
        ],
        "core_concepts": [
            {
                "name": "Ordering invariant",
                "description": "Left subtree keys are smaller; right subtree keys are larger.",
                "importance": "Core",
            },
            {
                "name": "In-order traversal",
                "description": "Visits keys in sorted order.",
                "importance": "Supporting",
            },
        ],
        "learning_sequence": [
            {"concept": "Node structure", "rationale": "Start from the node and its children."},
            {"concept": "Ordering invariant", "rationale": "The invariant explains why search works."},
        ],
        "academic_depth": {
            "level": "intermediate",
            "rationale": "Requires basic recursion fluency.",
            "exam_focus": ["Complexity of search"],
        },
        "boundaries": ["Excludes self-balancing trees such as AVL rotations."],
        "assumptions": ["The student already knows binary trees."],
        "ambiguity": {"is_ambiguous": False, "notes": "", "alternative_interpretations": []},
        "subtopics": [
            {
                "title": "Search path",
                "description": "How comparisons choose a branch.",
                "learning_goal": "Trace a lookup step by step.",
            }
        ],
        "prerequisites": [
            {"concept": "Binary trees", "why_needed": "BSTs extend binary trees."}
        ],
        "relevant_examples": [
            {"kind": "Worked example", "description": "Insert 8, 3, 10 and observe the order."}
        ],
        "recommended_visualisations": ["Small annotated tree diagram"],
        "technical_content": {
            "mathematical": [],
            "algorithmic": ["Search pseudocode"],
            "programming": [],
        },
        "exam_focus": ["Why search is O(h)"],
    }


def valid_ambiguous_payload(
    *,
    subject: str = "Programming for AI",
    topic: str = "Machine learning",
) -> dict[str, Any]:
    payload = valid_in_scope_payload(subject=subject, topic=topic)
    payload.update(
        {
            "interpreted_topic": "Machine learning (broad)",
            "scope_status": "ambiguous",
            "scope_notes": "Machine learning is broad and could mean many directions.",
            "topic_summary": "A broad field rather than a single study topic.",
            "learning_objectives": [],
            "core_concepts": [],
            "learning_sequence": [],
            "boundaries": [],
            "subtopics": [],
            "prerequisites": [],
            "relevant_examples": [],
            "recommended_visualisations": [],
            "technical_content": {"mathematical": [], "algorithmic": [], "programming": []},
            "exam_focus": [],
            "ambiguity": {
                "is_ambiguous": True,
                "notes": "The term spans supervised learning, deep learning, and applications.",
                "alternative_interpretations": [
                    "ML fundamentals (supervised learning)",
                    "Deep learning for vision",
                ],
            },
        }
    )
    payload["academic_depth"] = {
        "level": "foundational",
        "rationale": "A clarification decides the depth.",
        "exam_focus": [],
    }
    return payload


def valid_out_of_scope_payload(
    *,
    subject: str = "Data Structures",
    topic: str = "Supply and demand fundamentals",
) -> dict[str, Any]:
    payload = valid_in_scope_payload(subject=subject, topic=topic)
    payload.update(
        {
            "interpreted_topic": "Supply and demand fundamentals",
            "scope_status": "out_of_scope",
            "scope_notes": "Economics topics do not fit Data Structures; try a computing angle.",
            "topic_summary": "An economics concept unrelated to data structures.",
            "learning_objectives": [],
            "core_concepts": [],
            "learning_sequence": [],
            "boundaries": [],
            "subtopics": [],
            "prerequisites": [],
            "relevant_examples": [],
            "recommended_visualisations": [],
            "technical_content": {"mathematical": [], "algorithmic": [], "programming": []},
            "exam_focus": [],
            "ambiguity": {"is_ambiguous": False, "notes": "", "alternative_interpretations": []},
        }
    )
    payload["academic_depth"] = {
        "level": "foundational",
        "rationale": "No subject-relevant depth applies.",
        "exam_focus": [],
    }
    return payload
