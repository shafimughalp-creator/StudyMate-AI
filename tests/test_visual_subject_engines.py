"""Tests for the five Phase 6 subject visual engines.

These tests exercise real behaviour: classification of supported and unsupported
topic families, the structure and safety of generated scene steps, service
dispatch, and the visual freshness guard. They do not just instantiate engines.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from _phase3_data import valid_in_scope_payload
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.visualization.engines.civics_economy import CivicsEconomyEngine
from studymate.visualization.engines.computer_assembly import ComputerAssemblyEngine
from studymate.visualization.engines.professional_practices import ProfessionalPracticesEngine
from studymate.visualization.engines.programming_ai import ProgrammingAIEngine
from studymate.visualization.engines.software_engineering import SoftwareEngineeringEngine
from studymate.visualization.registry import default_engines, engine_for_subject
from studymate.visualization.service import VisualLearningService
from studymate.ui.visual_section import visuals_are_current

SUBJECTS = load_subjects()

_ENGINES = {
    "Programming for AI": ProgrammingAIEngine(),
    "Software Engineering": SoftwareEngineeringEngine(),
    "Professional Practices": ProfessionalPracticesEngine(),
    "Civics and Economy": CivicsEconomyEngine(),
    "Computer Assembly": ComputerAssemblyEngine(),
}


def _blueprint(topic: str, subject_name: str, *, interpreted: str | None = None):
    subject = get_subject_by_name(subject_name, SUBJECTS)
    assert subject is not None
    bp = validate_topic_analysis(
        valid_in_scope_payload(subject=subject_name, topic=topic),
        subject=subject,
        original_topic=topic,
    )
    if interpreted is not None:
        bp = replace(bp, interpreted_topic=interpreted)
    return bp


SUPPORTED_CASES = [
    # Programming for AI
    ("Programming for AI", "Python fundamentals", "variables"),
    ("Programming for AI", "Data structures in Python", "collections"),
    ("Programming for AI", "Functions and modules", "functions"),
    ("Programming for AI", "Recursion and the call stack", "recursion"),
    ("Programming for AI", "Classes and objects", "classes"),
    ("Programming for AI", "Exception handling with try except", "exceptions"),
    ("Programming for AI", "File handling with open and close", "files"),
    ("Programming for AI", "Nested loops and iteration", "loops"),
    ("Programming for AI", "If else conditionals", "conditionals"),
    ("Programming for AI", "Operator precedence in expressions", "operators"),
    ("Programming for AI", "Binary search algorithm execution", "algorithm"),
    ("Programming for AI", "NumPy and pandas basics", "dataframes"),
    # Software Engineering
    ("Software Engineering", "Software development life cycle", "sdlc"),
    ("Software Engineering", "Agile Scrum sprint cycle", "agile"),
    ("Software Engineering", "Requirements engineering", "requirements"),
    ("Software Engineering", "Design principles and patterns", "design"),
    ("Software Engineering", "Strategy design pattern", "pattern"),
    ("Software Engineering", "UML class diagram for an order system", "uml"),
    ("Software Engineering", "Sequence diagram for a login flow", "sequence"),
    ("Software Engineering", "Use case modelling for a library", "use_case"),
    ("Software Engineering", "Testing and quality assurance", "testing"),
    ("Software Engineering", "Version control and collaboration", "version_control"),
    ("Software Engineering", "Software maintenance and technical debt", "maintenance"),
    ("Software Engineering", "Project management and risk", "project"),
    ("Software Engineering", "Software metrics and cyclomatic complexity", "metrics"),
    # Professional Practices
    ("Professional Practices", "Professional ethics and codes of conduct", "ethics"),
    ("Professional Practices", "Code of conduct for engineers", "conduct"),
    ("Professional Practices", "Intellectual property and plagiarism", "ip"),
    ("Professional Practices", "Data privacy and confidentiality", "privacy"),
    ("Professional Practices", "Legal compliance and contracts", "legal"),
    ("Professional Practices", "Workplace communication and teamwork", "communication"),
    ("Professional Practices", "Harassment and respectful workplace", "workplace"),
    ("Professional Practices", "Health and safety risk assessment", "safety"),
    ("Professional Practices", "Continuing professional development", "cpd"),
    ("Professional Practices", "Quality assurance and audit governance", "quality"),
    ("Professional Practices", "Sustainability and social responsibility", "sustainability"),
    # Civics and Economy
    ("Civics and Economy", "Separation of powers and checks and balances", "branches"),
    ("Civics and Economy", "Constitutional rights and rule of law", "constitution"),
    ("Civics and Economy", "How a bill becomes law", "lawmaking"),
    ("Civics and Economy", "Elections and voting systems", "elections"),
    ("Civics and Economy", "Supply and demand equilibrium", "supply_demand"),
    ("Civics and Economy", "Market structures monopoly and oligopoly", "market_structures"),
    ("Civics and Economy", "How does inflation affect the economy", "macro"),
    ("Civics and Economy", "Fiscal policy and government budgets", "fiscal"),
    ("Civics and Economy", "Monetary policy and interest rates", "monetary"),
    ("Civics and Economy", "International trade and tariffs", "trade"),
    ("Civics and Economy", "Circular flow of income", "circular_flow"),
    ("Civics and Economy", "Economic development and poverty", "development"),
    # Computer Assembly
    ("Computer Assembly", "PC components and their functions", "components"),
    ("Computer Assembly", "Assembling a PC step by step", "assembly"),
    ("Computer Assembly", "ESD safety precautions", "safety"),
    ("Computer Assembly", "CPU and motherboard compatibility", "compatibility"),
    ("Computer Assembly", "BIOS UEFI boot process", "boot"),
    ("Computer Assembly", "Cooling and airflow", "cooling"),
    ("Computer Assembly", "Power supply wattage and connectors", "power"),
    ("Computer Assembly", "SSD and HDD storage comparison", "storage"),
    ("Computer Assembly", "Troubleshooting no display", "troubleshooting"),
    ("Computer Assembly", "Upgrade the graphics card", "upgrade"),
    ("Computer Assembly", "Expansion cards and peripherals", "peripherals"),
]


@pytest.mark.parametrize(("subject", "topic", "family"), SUPPORTED_CASES)
def test_supported_topics_classify_to_expected_family(subject, topic, family):
    engine = _ENGINES[subject]
    bp = _blueprint(topic, subject)
    assert engine.supports(bp), f"{subject}: {topic} not supported"
    experiences = engine.plan(bp)
    assert len(experiences) == 1
    exp = experiences[0]
    assert exp.payload["family"] == family
    assert exp.kind == "html_svg"
    assert exp.renderer == "scene_player"
    assert exp.subject == subject
    assert exp.topic == topic
    assert exp.title and exp.caption and exp.alt_text and exp.textual_outline
    assert len(exp.steps) >= 2


@pytest.mark.parametrize(("subject", "topic", "_family"), SUPPORTED_CASES)
def test_scene_steps_are_self_contained_and_safe(subject, topic, _family):
    exp = _ENGINES[subject].plan(_blueprint(topic, subject))[0]
    for step in exp.steps:
        state = step.state
        assert state["kind"] == "scene"
        assert isinstance(state["html"], str) and state["html"].strip()
        assert step.title and step.explanation
        # never break out of the embedding <script> or load remote assets
        assert "</script" not in state["html"].casefold()
        assert "http://" not in state["html"].casefold()
        assert "https://" not in state["html"].casefold()


UNSUPPORTED_CASES = [
    ("Programming for AI", "Introduction to machine learning workflows", "Machine Learning Workflows"),
    ("Programming for AI", "Asyncio event loop internals", "Concurrency / Async Runtime"),
    ("Software Engineering", "Kubernetes microservice deployment", "Cloud / Kubernetes Deployment"),
    ("Software Engineering", "Formal verification and model checking", "Formal Methods / Model Checking"),
    ("Professional Practices", "Tax calculation for freelancers", "Tax or Financial Advice"),
    ("Professional Practices", "Immigration advice for a specific statute", "Jurisdiction-Specific Legal Advice"),
    ("Civics and Economy", "Econometric regression forecasting", "Econometric Modelling / Forecasting"),
    ("Civics and Economy", "Stock market prediction and trading strategy", "Investment or Trading Advice"),
    ("Computer Assembly", "CPU overclock and benchmark score", "Overclocking and Benchmarking"),
    ("Computer Assembly", "Board-level soldering and micro-soldering repair", "Board-Level Soldering / Micro-Repair"),
]


@pytest.mark.parametrize(("subject", "topic", "detected"), UNSUPPORTED_CASES)
def test_unsupported_families_return_honest_fallback(subject, topic, detected):
    engine = _ENGINES[subject]
    bp = _blueprint(topic, subject)
    assert engine.supports(bp), f"{subject}: {topic} should be recognized as unsupported"
    experiences = engine.plan(bp)
    assert len(experiences) == 1
    exp = experiences[0]
    assert exp.kind == "fallback_text"
    assert exp.renderer == "fallback_text"
    assert exp.payload["family"] == "unsupported"
    assert exp.payload["detected"] == detected
    assert exp.steps == ()
    assert "not have a dedicated" in exp.caption


def test_original_topic_precedence_beats_interpreted_text():
    bp = _blueprint(
        "Data structures in Python",
        "Programming for AI",
        interpreted="machine learning model training workflows",
    )
    engine = ProgrammingAIEngine()
    assert engine._family(bp) == "collections"
    exp = engine.plan(bp)[0]
    assert exp.payload["family"] == "collections"


def test_unsupported_detected_from_interpreted_text_when_original_is_generic():
    bp = _blueprint(
        "Working with datasets",
        "Programming for AI",
        interpreted="machine learning model training and evaluation",
    )
    engine = ProgrammingAIEngine()
    assert engine._family(bp).startswith("unsupported:")
    exp = engine.plan(bp)[0]
    assert exp.kind == "fallback_text"


def test_unrelated_topic_never_gets_a_wrong_visual():
    # A civics topic accidentally entered under Software Engineering must not be
    # forced into a software-engineering diagram.
    bp = _blueprint("How a bill becomes law", "Software Engineering")
    engine = SoftwareEngineeringEngine()
    assert not engine.supports(bp)
    assert engine.plan(bp) == []


@pytest.mark.parametrize("subject", list(_ENGINES))
def test_registry_dispatches_each_subject_engine(subject):
    engine = engine_for_subject(subject)
    assert engine is not None
    assert engine.subject == subject
    assert engine.subject in {e.subject for e in default_engines()}


def test_registry_contains_all_six_subject_engines():
    subjects = {engine.subject for engine in default_engines()}
    assert subjects == {
        "Programming for AI",
        "Software Engineering",
        "Computer Assembly",
        "Professional Practices",
        "Civics and Economy",
        "Data Structures",
    }


@pytest.mark.parametrize(("subject", "topic", "family"), SUPPORTED_CASES[:6] + SUPPORTED_CASES[12:18] + SUPPORTED_CASES[25:28] + SUPPORTED_CASES[36:39] + SUPPORTED_CASES[48:52])
def test_service_dispatches_supported_experiences(subject, topic, family):
    result = VisualLearningService().run(_blueprint(topic, subject))
    assert result.experiences
    exp = result.experiences[0]
    assert exp.renderer == "scene_player"
    assert exp.kind == "html_svg"
    assert exp.payload["family"] == family
    assert exp.subject == subject
    assert any("supported visual experience" in reason for reason in result.selection_reasons)
    assert result.generated_specs  # Graphviz reference/fallback still built


@pytest.mark.parametrize(("subject", "topic", "detected"), UNSUPPORTED_CASES[:5])
def test_service_surfaces_unsupported_fallback(subject, topic, detected):
    result = VisualLearningService().run(_blueprint(topic, subject))
    assert result.experiences
    exp = result.experiences[0]
    assert exp.kind == "fallback_text"
    assert exp.payload["detected"] == detected
    assert any("unsupported specialized family" in reason for reason in result.selection_reasons)


class _FakeAnalysis:
    def __init__(self, subject: str, topic: str, in_scope: bool = True):
        self.subject = subject
        self.original_topic = topic
        self.is_in_scope = in_scope


class _FakeSubject:
    def __init__(self, name: str):
        self.name = name


def test_freshness_guard_accepts_matching_topic():
    analysis = _FakeAnalysis("Data Structures", "AVL tree rotations")
    assert visuals_are_current(analysis, _FakeSubject("Data Structures"), "AVL tree rotations")


def test_freshness_guard_rejects_stale_topic():
    analysis = _FakeAnalysis("Data Structures", "AVL tree rotations")
    assert not visuals_are_current(analysis, _FakeSubject("Data Structures"), "Bubble sort")


def test_freshness_guard_allows_empty_topic_slot():
    analysis = _FakeAnalysis("Data Structures", "AVL tree rotations")
    assert visuals_are_current(analysis, _FakeSubject("Data Structures"), "   ")


def test_freshness_guard_rejects_subject_or_scope_mismatch():
    analysis = _FakeAnalysis("Civics and Economy", "Supply and demand")
    assert not visuals_are_current(analysis, _FakeSubject("Data Structures"), "Supply and demand")
    out_of_scope = _FakeAnalysis("Civics and Economy", "Supply and demand", in_scope=False)
    assert not visuals_are_current(out_of_scope, _FakeSubject("Civics and Economy"), "Supply and demand")
    assert not visuals_are_current(None, _FakeSubject("Civics and Economy"), "Supply and demand")
    assert not visuals_are_current(analysis, None, "Supply and demand")
