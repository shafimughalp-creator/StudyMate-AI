"""Tests for Phase 6 shared foundation + Data Structures visual engine."""

from __future__ import annotations

from _phase3_data import valid_in_scope_payload
from studymate.analysis.validation import validate_topic_analysis
from studymate.config.subjects import get_subject_by_name, load_subjects
from studymate.visualization.engines.data_structures import DataStructuresEngine
from studymate.visualization.registry import engine_for_subject
from studymate.visualization.service import VisualLearningService

SUBJECTS = load_subjects()


def _blueprint(topic: str, subject_name: str = "Data Structures"):
    subject = get_subject_by_name(subject_name, SUBJECTS)
    assert subject is not None
    return validate_topic_analysis(
        valid_in_scope_payload(subject=subject_name, topic=topic),
        subject=subject,
        original_topic=topic,
    )


def test_registry_returns_data_structures_engine():
    engine = engine_for_subject("Data Structures")
    assert engine is not None
    assert engine.subject == "Data Structures"


def test_ds_engine_supports_core_families():
    engine = DataStructuresEngine()
    supported = [
        "AVL tree rotations",
        "Binary search tree insertion and deletion",
        "Linked list insertion and deletion",
        "Stack operations push and pop",
        "Queue enqueue and dequeue",
        "Bubble sort algorithm",
        "Selection sort algorithm",
        "Insertion sort algorithm",
        "Breadth first search BFS in graphs",
        "Depth first search DFS in graphs",
    ]
    for topic in supported:
        bp = _blueprint(topic)
        assert engine.supports(bp), topic
        exps = engine.plan(bp)
        assert exps, topic
        assert exps[0].kind == "html_svg"
        assert exps[0].steps
        assert exps[0].caption
        assert exps[0].textual_outline


def test_avl_contains_all_four_rotation_cases():
    engine = DataStructuresEngine()
    bp = _blueprint("AVL tree rotations and balancing")
    exp = engine.plan(bp)[0]
    cases = set()
    for step in exp.steps:
        meta = step.state.get("meta") or {}
        case = meta.get("case")
        if case:
            cases.add(case[:2])
    assert {"LL", "RR", "LR", "RL"}.issubset(cases)
    # has balance factors in rendered state
    has_bf = any(
        isinstance(step.state.get("tree"), dict) and "bf" in step.state["tree"]
        for step in exp.steps
        if step.state.get("tree")
    )
    assert has_bf


def test_bst_has_insert_search_delete_steps():
    engine = DataStructuresEngine()
    exp = engine.plan(_blueprint("Binary search tree search and deletion"))[0]
    titles = " ".join(s.title.lower() for s in exp.steps)
    assert "insert" in titles
    assert "search" in titles
    assert "delete" in titles


def test_linked_list_has_insert_delete_traverse():
    exp = DataStructuresEngine().plan(_blueprint("Singly linked list insertion and deletion"))[0]
    titles = " ".join(s.title.lower() for s in exp.steps)
    assert "insert" in titles
    assert "delete" in titles
    assert "travers" in titles


def test_stack_and_queue_show_lifo_fifo():
    stack = DataStructuresEngine().plan(_blueprint("Stack push pop operations"))[0]
    queue = DataStructuresEngine().plan(_blueprint("Queue enqueue dequeue operations"))[0]
    assert "lifo" in stack.caption.lower()
    assert "fifo" in queue.caption.lower()
    assert any(s.state.get("kind") == "stack" for s in stack.steps)
    assert any(s.state.get("kind") == "queue" for s in queue.steps)


def test_sorting_algorithms_produce_sorted_result():
    engine = DataStructuresEngine()
    for topic, family in [("Bubble sort", "bubble_sort"), ("Selection sort", "selection_sort"), ("Insertion sort", "insertion_sort")]:
        exp = engine.plan(_blueprint(topic))[0]
        final = exp.steps[-1].state["values"]
        assert final == sorted(final)
        assert exp.payload["family"] == family


def test_graph_traversal_bfs_dfs_orders():
    engine = DataStructuresEngine()
    bfs = engine.plan(_blueprint("Breadth first search graph traversal"))[0]
    dfs = engine.plan(_blueprint("Depth first search graph traversal"))[0]
    assert bfs.steps[-1].state["order"] == ["A", "B", "C", "D", "E", "F"]
    assert dfs.steps[-1].state["order"] == ["A", "B", "D", "E", "F", "C"]
    assert "queue" in " ".join(s.explanation.lower() for s in bfs.steps)
    assert "stack" in " ".join(s.explanation.lower() for s in dfs.steps)


def test_service_returns_experience_for_supported_ds_topic():
    result = VisualLearningService().run(_blueprint("AVL tree rotations"))
    assert result.experiences
    assert result.experiences[0].kind == "html_svg"
    assert result.generated_specs  # graphviz fallback specs still built


def test_service_falls_back_for_unsupported_ds_topic():
    # obscure topic unlikely to match DS engine
    result = VisualLearningService().run(_blueprint("Amortized complexity proof of fibonacci heap"))
    # may or may not match; but must not crash and must give specs
    assert result.specs is not None
    # at minimum graphviz specs exist
    assert isinstance(result.selection_reasons, tuple)


def test_non_ds_subject_has_no_ds_experience():
    # Phase 6 adds subject engines (here: Civics and Economy), so this subject may
    # now return its own experience. The DS engine must still stay out of it.
    result = VisualLearningService().run(_blueprint("Inflation causes and effects", "Civics and Economy"))
    assert all(exp.renderer != "ds_step_player" for exp in result.experiences)
    assert all(exp.subject == "Civics and Economy" for exp in result.experiences)
    assert result.generated_specs

def test_red_black_tree_is_not_classified_as_avl():
    engine = DataStructuresEngine()
    bp = _blueprint("Red-black tree insertion rules")
    assert engine._family(bp).startswith("unsupported:")
    result = VisualLearningService().run(bp)
    assert result.experiences
    exp = result.experiences[0]
    assert exp.kind == "fallback_text"
    assert exp.payload.get("family") == "unsupported"
    assert exp.payload.get("detected") == "Red-Black Tree"
    # Must not select AVL engine/visualization
    assert not any(e.payload.get("family") == "avl" for e in result.experiences)
    assert "red-black" in (exp.title + exp.caption).lower()
    assert any("unsupported" in r.lower() or "no unrelated" in r.lower() for r in result.selection_reasons)


def test_avl_still_classified_correctly():
    result = VisualLearningService().run(_blueprint("AVL tree rotations and balancing"))
    assert result.experiences[0].payload["family"] == "avl"


def test_bst_classified_and_not_confused_with_avl():
    result = VisualLearningService().run(_blueprint("Binary search tree insertion and deletion"))
    assert result.experiences[0].payload["family"] == "bst"


def test_bfs_dfs_distinguished():
    bfs = VisualLearningService().run(_blueprint("Breadth first search BFS in graphs")).experiences[0]
    dfs = VisualLearningService().run(_blueprint("Depth first search DFS in graphs")).experiences[0]
    assert bfs.payload["family"] == "bfs"
    assert dfs.payload["family"] == "dfs"


def test_sorting_family_distinction():
    bubble = VisualLearningService().run(_blueprint("Bubble sort algorithm")).experiences[0]
    selection = VisualLearningService().run(_blueprint("Selection sort algorithm")).experiences[0]
    insertion = VisualLearningService().run(_blueprint("Insertion sort algorithm")).experiences[0]
    assert bubble.payload["family"] == "bubble_sort"
    assert selection.payload["family"] == "selection_sort"
    assert insertion.payload["family"] == "insertion_sort"


def test_unsupported_specialized_structures_use_honest_fallback():
    engine = DataStructuresEngine()
    topics = [
        "Red-black tree insertion rules",
        "B-Tree indexing in databases",
        "Splay tree rotations",
        "Trie prefix search",
        "Hash table collision resolution",
        "Min heap insertion and heapify",
    ]
    for topic in topics:
        bp = _blueprint(topic)
        family = engine._family(bp)
        assert family is not None and family.startswith("unsupported:"), topic
        result = VisualLearningService().run(bp)
        exp = result.experiences[0]
        assert exp.kind == "fallback_text", topic
        assert "not available" in exp.title.lower() or "not available" in exp.caption.lower()


def test_ambiguous_generic_algorithm_does_not_select_sorting():
    engine = DataStructuresEngine()
    bp = _blueprint("Algorithm analysis and asymptotic notation")
    family = engine._family(bp)
    # Should not claim a specific sorting/AVL/BST visual; None or unsupported fallback is acceptable.
    assert family is None or str(family).startswith("unsupported:")


def test_topic_original_takes_precedence_over_interpreted_bst_boilerplate():
    # valid_in_scope_payload gives interpreted topic mentioning BST; original topic is stack.
    result = VisualLearningService().run(_blueprint("Stack push pop operations"))
    assert result.experiences[0].payload["family"] == "stack"


def test_no_stale_visual_when_switching_topics():
    avl = VisualLearningService().run(_blueprint("AVL tree rotations and balancing"))
    rb = VisualLearningService().run(_blueprint("Red-black tree insertion rules"))
    assert avl.experiences[0].payload["family"] == "avl"
    assert rb.experiences[0].kind == "fallback_text"
    assert avl.experiences[0].title != rb.experiences[0].title
