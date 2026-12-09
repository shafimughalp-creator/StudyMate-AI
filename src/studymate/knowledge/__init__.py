"""Structured academic knowledge maps (Phase 7 Stage 2B).

These maps provide concept-level academic relationships for all six approved
subjects. They are a reasoning aid for future visual/teaching intelligence and
must not be treated as topic whitelists or as a replacement for Phase 3
analysis.
"""

from studymate.knowledge.models import (
    Concept,
    EvidenceItem,
    KnowledgeMap,
    Relationship,
    VisualRelationship,
)
from studymate.knowledge.service import (
    KnowledgeMapError,
    KnowledgeMapValidationError,
    find_concept,
    get_concept,
    load_all_knowledge_maps,
    load_knowledge_map,
    validate_knowledge_map,
)

__all__ = [
    "Concept",
    "EvidenceItem",
    "KnowledgeMap",
    "KnowledgeMapError",
    "KnowledgeMapValidationError",
    "Relationship",
    "VisualRelationship",
    "find_concept",
    "get_concept",
    "load_all_knowledge_maps",
    "load_knowledge_map",
    "validate_knowledge_map",
]
