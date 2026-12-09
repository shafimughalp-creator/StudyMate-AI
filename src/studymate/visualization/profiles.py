"""Subject presentation profiles for Phase 6.

Profiles adapt presentation only - layout direction, node shapes, and titles.
They never change academic meaning or invent relationships.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SubjectVisualProfile:
    subject: str
    rankdir: str = "LR"
    root_shape: str = "oval"
    concept_shape: str = "box"
    subtopic_shape: str = "component"
    prerequisite_shape: str = "diamond"
    step_shape: str = "box"
    hierarchy_title: str = "Concept structure"
    sequence_title: str = "Learning flow"
    prerequisite_title: str = "Prerequisites"


_PROFILES: dict[str, SubjectVisualProfile] = {
    "Programming for AI": SubjectVisualProfile(
        subject="Programming for AI",
        rankdir="LR",
        concept_shape="box",
        subtopic_shape="component",
        hierarchy_title="Concept structure",
        sequence_title="Algorithm flow",
        prerequisite_title="Prerequisites",
    ),
    "Software Engineering": SubjectVisualProfile(
        subject="Software Engineering",
        rankdir="LR",
        concept_shape="component",
        subtopic_shape="folder",
        hierarchy_title="Component relationships",
        sequence_title="Delivery sequence",
        prerequisite_title="Required background",
    ),
    "Computer Assembly": SubjectVisualProfile(
        subject="Computer Assembly",
        rankdir="TB",
        concept_shape="box3d",
        subtopic_shape="tab",
        hierarchy_title="System components",
        sequence_title="Assembly order",
        prerequisite_title="Required tools and knowledge",
    ),
    "Professional Practices": SubjectVisualProfile(
        subject="Professional Practices",
        rankdir="LR",
        concept_shape="note",
        subtopic_shape="box",
        hierarchy_title="Practice structure",
        sequence_title="Decision process",
        prerequisite_title="Prerequisites",
    ),
    "Civics and Economy": SubjectVisualProfile(
        subject="Civics and Economy",
        rankdir="LR",
        concept_shape="ellipse",
        subtopic_shape="box",
        hierarchy_title="Institutional structure",
        sequence_title="Policy process",
        prerequisite_title="Background knowledge",
    ),
    "Data Structures": SubjectVisualProfile(
        subject="Data Structures",
        rankdir="TB",
        concept_shape="box",
        subtopic_shape="component",
        hierarchy_title="Concept tree",
        sequence_title="Learning path",
        prerequisite_title="Prerequisites",
    ),
}

_DEFAULT = SubjectVisualProfile(subject="General")


def profile_for(subject_name: str) -> SubjectVisualProfile:
    return _PROFILES.get(subject_name, _DEFAULT)


def all_profiles() -> tuple[SubjectVisualProfile, ...]:
    return tuple(_PROFILES.values())


def shape_for_role(role: str, profile: SubjectVisualProfile) -> str:
    return {
        "topic": profile.root_shape,
        "concept": profile.concept_shape,
        "subtopic": profile.subtopic_shape,
        "prerequisite": profile.prerequisite_shape,
        "step": profile.step_shape,
    }.get(role, "box")
