"""Comparative relevance evaluation: previous rule vs concept-aware rule.

A deterministic, labelled dataset across the six subjects measures precision,
recall, F1, and false-positive/false-negative rates for both the previous
baseline rule and the current concept-aware assessment.
"""

from __future__ import annotations

from _phase3_data import valid_in_scope_payload
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.research.discovery import to_research_source
from studymate.research.providers.base import RawSource
from studymate.research.relevance import (
    _bigrams,
    _token_sequence,
    assess_relevance,
    build_relevance_index,
    terms,
)

SUBJECTS = load_subjects()


def _blueprint(
    subject_name: str,
    concepts: list[tuple[str, str]],
    subtopics: list[str],
    topic: str,
):
    subject = get_subject_by_name(subject_name, SUBJECTS)
    assert subject is not None
    payload = valid_in_scope_payload(subject=subject_name, topic=topic)
    payload["interpreted_topic"] = topic
    payload["topic_summary"] = f"University-level study of {topic}."
    payload["academic_scope"] = f"Core academic scope of {topic} within {subject_name}."
    payload["learning_objectives"] = [
        f"Explain the role of {concepts[0][0]} in {topic}.",
        f"Apply {concepts[1][0]} to practical problems in {topic}.",
    ]
    payload["core_concepts"] = [
        {"name": name, "description": description, "importance": "Core"}
        for name, description in concepts
    ]
    payload["subtopics"] = [
        {"title": title, "description": f"{title} in context.", "learning_goal": f"Understand {title}."}
        for title in subtopics
    ]
    payload["learning_sequence"] = [
        {"concept": name, "rationale": f"Builds toward {topic}."} for name, _ in concepts
    ]
    payload["prerequisites"] = [{"concept": "Basic background", "why_needed": "Context for the topic."}]
    return validate_topic_analysis(payload, subject=subject, original_topic=topic)


def _raw(title: str, abstract: str, slug: str) -> RawSource:
    return RawSource(
        provider="openalex",
        title=title,
        institution="Example Press",
        publication_date="2021-01-01",
        doi=f"10.1234/{slug}",
        url=f"https://example.org/{slug}",
        abstract=abstract,
        source_type="academic_paper",
        peer_review_status="published_unverified",
    )


def _baseline_kept(source, index) -> bool:
    """The previous-generation rule: strong phrase or two named concepts."""
    text = f"{source.title} {source.abstract}"
    source_terms = terms(text)
    source_bigrams = _bigrams(_token_sequence(text))
    strong = bool(source_bigrams & set(index.strong_bigrams))
    concepts = sum(
        1 for profile in index.concepts.values() if len(source_terms & profile.name_terms) >= 2
    )
    return strong or concepts >= 2


CASES = [
    # (subject, concepts, subtopics, topic, title, abstract, expected_relevant)
    (
        "Programming for AI",
        [("Attention Mechanisms", "Query-key-value weighting in neural networks"), ("Transformer Architecture", "Encoder-decoder stacks with self-attention layers")],
        ["Self-Attention", "Positional Encoding"],
        "Attention mechanisms in transformer models",
        "Multi-head attention in transformer architectures",
        "We study attention mechanisms inside transformer architectures, including self-attention and positional encoding for sequence models.",
        True,
    ),
    (
        "Programming for AI",
        [("Attention Mechanisms", "Query-key-value weighting in neural networks"), ("Transformer Architecture", "Encoder-decoder stacks with self-attention layers")],
        ["Self-Attention", "Positional Encoding"],
        "Attention mechanisms in transformer models",
        "Aperture arrays for radio astronomy",
        "Phased arrays require careful signal analysis and data processing. We describe the array architecture and its performance model.",
        False,
    ),
    (
        "Data Structures",
        [("Dynamic Array", "Resizable contiguous buffer with capacity growth"), ("Amortized Analysis", "Average cost across a sequence of operations")],
        ["Growth Factor", "Reallocation Cost"],
        "Amortized analysis of dynamic arrays",
        "Resizable arrays and amortized growth",
        "We analyse dynamic array capacity doubling, resizable buffers, and amortized reallocation costs across append operations.",
        True,
    ),
    (
        "Software Engineering",
        [("Continuous Integration", "Automatically building and testing each change"), ("Deployment Pipelines", "Releasing artifacts to production environments")],
        ["Automated Testing", "Release Management"],
        "Continuous integration and deployment pipelines",
        "Continuous integration and delivery in practice",
        "We evaluate continuous integration pipelines with automated testing and release management for deployment.",
        True,
    ),
    (
        "Software Engineering",
        [("Continuous Integration", "Automatically building and testing each change"), ("Deployment Pipelines", "Releasing artifacts to production environments")],
        ["Automated Testing", "Release Management"],
        "Continuous integration and deployment pipelines",
        "Supply chain management for manufacturing",
        "We model inventory, logistics, and distribution decisions across a manufacturing supply chain.",
        False,
    ),
    (
        "Computer Assembly",
        [("Thermal Throttling", "Clock reduction when the processor overheats"), ("Cooling Solutions", "Heatsinks, fans, and thermal paste")],
        ["Thermal Paste", "Heatsink Design"],
        "CPU thermal throttling and cooling",
        "CPU thermal throttling and cooling solutions",
        "We measure thermal throttling under sustained CPU load and compare cooling solutions such as heatsink design and thermal paste application.",
        True,
    ),
    (
        "Computer Assembly",
        [("Thermal Throttling", "Clock reduction when the processor overheats"), ("Cooling Solutions", "Heatsinks, fans, and thermal paste")],
        ["Thermal Paste", "Heatsink Design"],
        "CPU thermal throttling and cooling",
        "Thermal imaging of wildlife habitats",
        "Infrared cameras reveal temperature patterns in animal habitats and support ecological analysis.",
        False,
    ),
    (
        "Professional Practices",
        [("Intellectual Property", "Copyright, patents, and ownership of creative work"), ("Software Licensing", "Legal terms governing use and distribution")],
        ["Copyright Law", "Ethical Decision Making"],
        "Intellectual property rights in software development",
        "Intellectual property and licensing for software teams",
        "This paper reviews intellectual property, software licensing, copyright law, and ethical decision making for developers.",
        True,
    ),
    (
        "Professional Practices",
        [("Intellectual Property", "Copyright, patents, and ownership of creative work"), ("Software Licensing", "Legal terms governing use and distribution")],
        ["Copyright Law", "Ethical Decision Making"],
        "Intellectual property rights in software development",
        "Real estate property law",
        "We analyse property rights, land ownership, and rental contracts for residential real estate.",
        False,
    ),
    (
        "Civics and Economy",
        [("Inflation", "Rising prices reducing money value"), ("Purchasing Power", "How much a currency can buy")],
        ["Consumer Price Index", "Monetary Policy"],
        "Inflation and its effect on purchasing power",
        "Inflation and purchasing power in household budgets",
        "We study inflation, consumer price index measurement, monetary policy, and household purchasing power.",
        True,
    ),
    (
        "Civics and Economy",
        [("Inflation", "Rising prices reducing money value"), ("Purchasing Power", "How much a currency can buy")],
        ["Consumer Price Index", "Monetary Policy"],
        "Inflation and its effect on purchasing power",
        "Inflationary cosmology of the early universe",
        "Cosmic inflation explains the early expansion of the universe and the origin of large-scale structure.",
        False,
    ),
    (
        "Data Structures",
        [("Ordering Invariant", "Left subtree smaller, right larger"), ("In-order Traversal", "Visiting nodes in sorted sequence")],
        ["Search Path", "Tree Balance"],
        "Binary search tree ordering",
        "Binary search tree ordering invariants",
        "We prove that the binary search tree ordering invariant guarantees sorted in-order traversal and analyse the search path.",
        True,
    ),
    (
        "Data Structures",
        [("Ordering Invariant", "Left subtree smaller, right larger"), ("In-order Traversal", "Visiting nodes in sorted sequence")],
        ["Search Path", "Tree Balance"],
        "Binary search tree ordering",
        "Decision trees for marketing segmentation",
        "We train decision trees to segment customers and evaluate marketing campaign performance.",
        False,
    ),
    (
        "Data Structures",
        [("Dynamic Array", "Resizable contiguous buffer with capacity growth"), ("Amortized Analysis", "Average cost across a sequence of operations")],
        ["Growth Factor", "Reallocation Cost"],
        "Amortized analysis of dynamic arrays",
        "Dynamic arrays in antenna design",
        "The dynamic array of antenna elements is controlled by a beamforming network for radar applications.",
        False,
    ),
    (
        "Data Structures",
        [("Dynamic Array", "Resizable contiguous buffer with capacity growth"), ("Amortized Analysis", "Average cost across a sequence of operations")],
        ["Growth Factor", "Reallocation Cost"],
        "Amortized analysis of dynamic arrays",
        "Social media and public discourse",
        "We review how social media platforms shape public discourse, using large datasets and computational analysis.",
        False,
    ),
    (
        "Software Engineering",
        [("Continuous Integration", "Automatically building and testing each change"), ("Deployment Pipelines", "Releasing artifacts to production environments")],
        ["Automated Testing", "Release Management"],
        "Continuous integration and deployment pipelines",
        "Machine learning operations: continuous deployment for models",
        "MLOps applies continuous integration and deployment pipelines to machine learning models, with automated testing and release management.",
        True,
    ),
]


def _metrics(predictions: list[bool], labels: list[bool]) -> dict[str, float]:
    tp = sum(1 for prediction, label in zip(predictions, labels) if prediction and label)
    fp = sum(1 for prediction, label in zip(predictions, labels) if prediction and not label)
    fn = sum(1 for prediction, label in zip(predictions, labels) if not prediction and label)
    tn = sum(1 for prediction, label in zip(predictions, labels) if not prediction and not label)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    total = len(labels)
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0,
        "false_negative_rate": fn / (fn + tp) if fn + tp else 0.0,
        "accuracy": (tp + tn) / total if total else 0.0,
    }


def _evaluate() -> tuple[dict[str, float], dict[str, float], list[bool], list[bool], list[bool]]:
    baseline_predictions: list[bool] = []
    improved_predictions: list[bool] = []
    labels: list[bool] = []
    for subject_name, concepts, subtopics, topic, title, abstract, expected in CASES:
        blueprint = _blueprint(subject_name, concepts, subtopics, topic)
        index = build_relevance_index(blueprint)
        source = to_research_source(_raw(title, abstract, slug=title.lower().replace(" ", "-")[:40]))
        baseline_predictions.append(_baseline_kept(source, index))
        improved_predictions.append(assess_relevance(source, index).kept)
        labels.append(expected)
    return (
        _metrics(baseline_predictions, labels),
        _metrics(improved_predictions, labels),
        baseline_predictions,
        improved_predictions,
        labels,
    )


def test_dataset_is_balanced_and_covers_all_six_subjects() -> None:
    assert len(CASES) == 16
    assert sum(1 for case in CASES if case[6]) == 8
    assert sum(1 for case in CASES if not case[6]) == 8
    subjects = {case[0] for case in CASES}
    assert len(subjects) == 6


def test_improved_engine_beats_the_previous_baseline() -> None:
    baseline, improved, baseline_predictions, improved_predictions, labels = _evaluate()
    assert improved["precision"] > baseline["precision"], (baseline, improved)
    assert improved["f1"] > baseline["f1"], (baseline, improved)
    assert improved["recall"] >= baseline["recall"], (baseline, improved)
    assert improved["precision"] >= 0.75, improved
    assert baseline_predictions != improved_predictions


def test_misleading_titles_and_incidental_mentions_are_rejected() -> None:
    titles = {
        "Dynamic arrays in antenna design",
        "Decision trees for marketing segmentation",
        "Inflationary cosmology of the early universe",
        "Social media and public discourse",
        "Aperture arrays for radio astronomy",
        "Thermal imaging of wildlife habitats",
        "Supply chain management for manufacturing",
    }
    _baseline, _improved, _bp, improved_predictions, labels = _evaluate()
    checked = 0
    for index, case in enumerate(CASES):
        if case[4] in titles:
            checked += 1
            assert improved_predictions[index] is False, case[4]
            assert labels[index] is False
    assert checked == len(titles)


def test_known_residual_false_positive_is_documented() -> None:
    """The only remaining FP is the legal 'property rights' overlap (see report)."""
    _baseline, _improved, _bp, improved_predictions, labels = _evaluate()
    false_positives = [
        CASES[index][4]
        for index in range(len(CASES))
        if improved_predictions[index] and not labels[index]
    ]
    assert false_positives == ["Real estate property law"]
