"""Data Structures visual engine (Phase 6, Stage 1).

Deterministic, template-based step visualizations for core DS topic families.
No external deps, no arbitrary code execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from studymate.analysis.models import TopicAnalysis
from studymate.visualization.models import VisualControl, VisualExperienceSpec, VisualStep


def _norm(text: str) -> str:
    return " ".join(str(text).casefold().split())


def _contains_any(text: str, *needles: str) -> bool:
    t = _norm(text)
    return any(n in t for n in needles)


def _blueprint_text(blueprint: TopicAnalysis) -> str:
    parts = [
        blueprint.original_topic,
        blueprint.interpreted_topic,
        " ".join(c.name for c in blueprint.core_concepts),
        " ".join(s.title for s in blueprint.subtopics),
        " ".join(s.concept for s in blueprint.learning_sequence),
        " ".join(p.concept for p in blueprint.prerequisites),
        " ".join(e.description for e in blueprint.relevant_examples),
        " ".join(blueprint.recommended_visualisations),
        " ".join(blueprint.technical_content.algorithmic),
        " ".join(blueprint.technical_content.programming),
    ]
    return _norm(" ".join(parts))


def _has_token(text: str, *tokens: str) -> bool:
    t = f" {_norm(text)} "
    return any(f" {_norm(tok)} " in t for tok in tokens)


_UNSUPPORTED_DS_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Red-Black Tree", ("red-black tree", "red black tree", "red-black", "red black")),
    ("B-Tree", ("b-tree", "b tree", "b+ tree", "b plus tree")),
    ("Splay Tree", ("splay tree", "splay")),
    ("Trie", ("trie", "prefix tree")),
    ("Hash Table", ("hash table", "hash map", "hashmap", "hashing")),
    ("Heap / Priority Queue", ("binary heap", "min heap", "max heap", "heapify", "priority queue", "fibonacci heap")),
    ("Segment Tree", ("segment tree", "fenwick tree", "binary indexed tree")),
)


def _detect_unsupported_ds(text: str) -> str | None:
    t = _norm(text)
    # Heap sort is a sorting topic (supported as sorting demo), not a heap data-structure visualizer request.
    if _contains_any(t, "heap sort"):
        # still allow heap sort to be handled by sorting logic
        # but block pure heap/prio-queue requests
        has_heap_structure = _contains_any(t, "binary heap", "min heap", "max heap", "heapify", "priority queue", "fibonacci heap")
        if not has_heap_structure:
            return None
    for name, needles in _UNSUPPORTED_DS_FAMILIES:
        if any(n in t for n in needles):
            # allow heap sort to fall through to sorting family
            if name == "Heap / Priority Queue" and _contains_any(t, "heap sort") and not _contains_any(t, "binary heap", "min heap", "max heap", "heapify", "priority queue", "fibonacci heap"):
                continue
            return name
    return None


def _controls(include_play: bool = True) -> tuple[VisualControl, ...]:
    controls = [VisualControl("prev", "Prev"), VisualControl("next", "Next"), VisualControl("reset", "Reset")]
    if include_play:
        controls.insert(1, VisualControl("play", "Play"))
    return tuple(controls)


def _outline(lines: list[str]) -> str:
    return "\n".join(f"- {line}" for line in lines)


# --------------------------- AVL / BST tree helpers ---------------------------

@dataclass
class _Node:
    key: int
    left: _Node | None = None
    right: _Node | None = None
    height: int = 1


def _h(n: _Node | None) -> int:
    return n.height if n else 0


def _upd(n: _Node) -> None:
    n.height = 1 + max(_h(n.left), _h(n.right))


def _bf(n: _Node | None) -> int:
    return (_h(n.left) - _h(n.right)) if n else 0


def _clone(n: _Node | None) -> _Node | None:
    if n is None:
        return None
    return _Node(n.key, _clone(n.left), _clone(n.right), n.height)


def _rot_right(y: _Node) -> _Node:
    x = y.left
    assert x is not None
    t2 = x.right
    x.right = y
    y.left = t2
    _upd(y)
    _upd(x)
    return x


def _rot_left(x: _Node) -> _Node:
    y = x.right
    assert y is not None
    t2 = y.left
    y.left = x
    x.right = t2
    _upd(x)
    _upd(y)
    return y


def _tree_to_dict(n: _Node | None) -> dict[str, Any] | None:
    if n is None:
        return None
    return {
        "id": f"n{n.key}",
        "label": str(n.key),
        "key": n.key,
        "height": _h(n),
        "bf": _bf(n),
        "left": _tree_to_dict(n.left),
        "right": _tree_to_dict(n.right),
    }


def _bst_insert(node: _Node | None, key: int) -> _Node:
    if node is None:
        return _Node(key)
    if key < node.key:
        node.left = _bst_insert(node.left, key)
    elif key > node.key:
        node.right = _bst_insert(node.right, key)
    return node


def _min_node(node: _Node) -> _Node:
    cur = node
    while cur.left is not None:
        cur = cur.left
    return cur


def _bst_delete(node: _Node | None, key: int) -> _Node | None:
    if node is None:
        return None
    if key < node.key:
        node.left = _bst_delete(node.left, key)
    elif key > node.key:
        node.right = _bst_delete(node.right, key)
    else:
        if node.left is None:
            return node.right
        if node.right is None:
            return node.left
        succ = _min_node(node.right)
        node.key = succ.key
        node.right = _bst_delete(node.right, succ.key)
    return node


def _avl_insert(node: _Node | None, key: int) -> tuple[_Node, list[dict[str, Any]]]:
    actions: list[dict[str, Any]] = []

    def ins(n: _Node | None) -> _Node:
        if n is None:
            return _Node(key)
        if key < n.key:
            n.left = ins(n.left)
        elif key > n.key:
            n.right = ins(n.right)
        else:
            return n
        _upd(n)
        b = _bf(n)
        if b > 1 and n.left and key < n.left.key:
            actions.append({"case": "LL", "at": n.key})
            return _rot_right(n)
        if b < -1 and n.right and key > n.right.key:
            actions.append({"case": "RR", "at": n.key})
            return _rot_left(n)
        if b > 1 and n.left and key > n.left.key:
            actions.append({"case": "LR", "at": n.key})
            n.left = _rot_left(n.left)
            n2 = _rot_right(n)
            return n2
        if b < -1 and n.right and key < n.right.key:
            actions.append({"case": "RL", "at": n.key})
            n.right = _rot_right(n.right)
            n2 = _rot_left(n)
            return n2
        return n

    new_root = ins(node)
    return new_root, actions


# --------------------------- Experience builders ---------------------------


def _avl_experience(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps: list[VisualStep] = []
    steps.append(VisualStep(
        "avl-start", "Start: empty AVL tree",
        "An AVL tree is a self-balancing BST. After each insert, compute node heights and balance factors (BF = height(left) - height(right)). If BF is outside [-1, 1], rotate.",
        {"kind": "avl", "tree": None, "active": [], "note": "BF must stay in {-1,0,1}"},
    ))

    values = [30, 20, 10, 25, 40, 50, 22, 27, 5]
    root: _Node | None = None
    seen_cases: set[str] = set()
    for value in values:
        before = _clone(root)
        root, actions = _avl_insert(root, value)
        if not actions:
            steps.append(VisualStep(
                f"avl-insert-{value}", f"Insert {value}",
                f"Insert {value} using BST ordering, then update heights/balance factors. No rotation needed.",
                {"kind": "avl", "tree": _tree_to_dict(root), "active": [value], "before": _tree_to_dict(before), "note": "Balanced"},
            ))
        else:
            case = actions[-1]["case"]
            seen_cases.add(case[:2])
            steps.append(VisualStep(
                f"avl-before-{value}", f"Insert {value} -> {case} imbalance",
                f"After inserting {value}, node {actions[-1]['at']} becomes unbalanced ({case} case). Rotation is required.",
                {"kind": "avl", "tree": _tree_to_dict(before), "active": [value, actions[-1]["at"]], "meta": {"case": case}, "note": f"{case} imbalance"},
            ))
            explain = {
                "LL": "LL case: right rotation at the unbalanced node restores balance.",
                "RR": "RR case: left rotation at the unbalanced node restores balance.",
                "LR": "LR case: left-rotate left child, then right-rotate the unbalanced node.",
                "RL": "RL case: right-rotate right child, then left-rotate the unbalanced node.",
            }.get(case, "Rotation restores balance.")
            steps.append(VisualStep(
                f"avl-after-{value}-{case}", f"{case} rotation applied",
                explain,
                {"kind": "avl", "tree": _tree_to_dict(root), "active": [value], "meta": {"case": case}, "note": f"{case} balanced"},
            ))

    # Ensure all four rotation cases are explicitly demonstrated.
    steps.append(VisualStep("avl-cases-intro", "Rotation cases (LL, RR, LR, RL)", "The next steps show each AVL rotation case explicitly with before/after states.", {"kind":"avl","tree":_tree_to_dict(root),"active":[],"note":"Rotation cases"}))
    for s in _explicit_rotation_demos_all():
        steps.append(s)

    steps.append(VisualStep(
        "avl-final", "Final balanced AVL tree",
        "All insertions are complete. Every node has balance factor in {-1, 0, 1}, so the tree remains height-balanced.",
        {"kind": "avl", "tree": _tree_to_dict(root), "active": [], "note": "Balanced"},
    ))

    return VisualExperienceSpec(
        experience_id="ds-avl",
        subject=blueprint.subject,
        topic=blueprint.original_topic,
        kind="html_svg",
        title="AVL tree insertions and rotations",
        caption="Step through AVL insertions. Each node shows its value and balance factor; rotations (LL, RR, LR, RL) rebalance the tree when needed.",
        alt_text="AVL tree visualization showing insertions, balance factors, and LL RR LR RL rotations.",
        textual_outline=_outline([
            "Insert keys using BST order, then update heights/balance factors.",
            "LL: single right rotation. RR: single left rotation.",
            "LR: left-rotate left child, then right-rotate node.",
            "RL: right-rotate right child, then left-rotate node.",
            "Final tree has all balance factors in {-1,0,1}.",
        ]),
        interaction_mode="step",
        controls=_controls(),
        steps=tuple(steps),
        payload={"family": "avl", "default_speed_ms": 1100},
        renderer="ds_step_player",
    )




def _explicit_rotation_demos_all() -> list[VisualStep]:
    demos: list[VisualStep] = []
    cases = [
        ("LL", [30, 20, 10], "LL case: left-left imbalance fixed by a single right rotation."),
        ("RR", [10, 20, 30], "RR case: right-right imbalance fixed by a single left rotation."),
        ("LR", [30, 10, 20], "LR case: left-right imbalance fixed by left rotation on left child, then right rotation."),
        ("RL", [10, 30, 20], "RL case: right-left imbalance fixed by right rotation on right child, then left rotation."),
    ]
    for name, values, explanation in cases:
        root: _Node | None = None
        for i, v in enumerate(values):
            before = _clone(root)
            root, actions = _avl_insert(root, v)
            if not actions:
                demos.append(VisualStep(f"case-{name}-{i}-{v}", f"{name} case: insert {v}", f"Insert {v} into the {name} demo tree.", {"kind":"avl","tree":_tree_to_dict(root),"active":[v],"meta":{"case":name},"note":f"{name} demo"}))
            else:
                case = actions[-1]["case"]
                demos.append(VisualStep(f"case-{name}-before-{v}", f"{name} case: imbalance after inserting {v}", explanation, {"kind":"avl","tree":_tree_to_dict(before),"active":[v],"meta":{"case":case},"note":f"{case} before"}))
                demos.append(VisualStep(f"case-{name}-after-{v}", f"{name} case: after {case} rotation", explanation + " The resulting tree is balanced.", {"kind":"avl","tree":_tree_to_dict(root),"active":[v],"meta":{"case":case},"note":f"{case} after"}))
    return demos


def _rl_demo_steps() -> list[VisualStep]:
    steps: list[VisualStep] = []
    root: _Node | None = None
    for v in [10, 30, 20]:
        before = _clone(root)
        root, actions = _avl_insert(root, v)
        if not actions:
            steps.append(VisualStep(f"rl-insert-{v}", f"RL demo: insert {v}", f"Insert {v}.", {"kind":"avl","tree":_tree_to_dict(root),"active":[v],"note":"RL demo"}))
        else:
            steps.append(VisualStep(f"rl-before-{v}", f"RL demo: insert {v} causes imbalance", "Inserting 20 into 10->30 creates a right-left imbalance.", {"kind":"avl","tree":_tree_to_dict(before),"active":[v],"note":"RL imbalance"}))
            for i,a in enumerate(actions):
                if a["case"] == "RL-step1":
                    steps.append(VisualStep(f"rl-s1-{i}", "RL step 1: right rotation on right child", "Rotate right child right to convert RL to RR.", {"kind":"avl","tree":a.get("mid"),"active":[20],"meta":{"case":"RL"},"note":"RL step 1"}))
                elif a["case"] == "RL-step2":
                    steps.append(VisualStep(f"rl-s2-{i}", "RL step 2: left rotation at root", "Rotate left at the unbalanced node. Balance restored.", {"kind":"avl","tree":a.get("after"),"active":[20],"meta":{"case":"RL"},"note":"RL step 2"}))
    return steps


# --------------------------- BST ---------------------------

def _bst_experience(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps: list[VisualStep] = []
    root: _Node | None = None
    values = [50, 30, 70, 20, 40, 60, 80]
    steps.append(VisualStep("bst-start", "Start: empty BST", "A Binary Search Tree keeps keys ordered: left < node < right.", {"kind":"bst","tree":None,"active":[],"note":"Empty BST"}))
    for v in values:
        path = []
        cur = root
        while cur is not None:
            path.append(cur.key)
            cur = cur.left if v < cur.key else cur.right
        root = _bst_insert(root, v)
        steps.append(VisualStep(f"bst-insert-{v}", f"Insert {v}", f"Compare {v} down the tree ({' -> '.join(map(str,path)) if path else 'root'}). Insert as a leaf while preserving BST order.", {"kind":"bst","tree":_tree_to_dict(root),"active":[v],"path":path,"note":"Insert"}))

    # search
    target = 60
    path = []
    cur = root
    found = False
    while cur is not None:
        path.append(cur.key)
        if target == cur.key:
            found = True
            break
        cur = cur.left if target < cur.key else cur.right
    steps.append(VisualStep("bst-search", f"Search for {target}", f"Traverse from root: {' -> '.join(map(str,path))}. {'Found' if found else 'Not found'} {target} by following BST comparisons.", {"kind":"bst","tree":_tree_to_dict(root),"active":[target],"path":path,"note":"Search path highlighted"}))

    # delete leaf
    root2 = _clone(root)
    root2 = _bst_delete(root2, 20)
    steps.append(VisualStep("bst-delete-leaf", "Delete 20 (leaf)", "20 is a leaf node. Remove it directly; BST order remains valid.", {"kind":"bst","tree":_tree_to_dict(root2),"active":[20],"note":"Delete leaf"}))
    # delete node with two children
    root3 = _clone(root2)
    root3 = _bst_delete(root3, 30)
    steps.append(VisualStep("bst-delete-two", "Delete 30 (two children)", "30 has two children. Replace it with its inorder successor (40), then remove the successor from the right subtree.", {"kind":"bst","tree":_tree_to_dict(root3),"active":[30,40],"note":"Delete node with two children"}))

    return VisualExperienceSpec(
        experience_id="ds-bst",
        subject=blueprint.subject,
        topic=blueprint.original_topic,
        kind="html_svg",
        title="Binary Search Tree operations",
        caption="Step through BST insertion, search, and deletion. The highlighted path shows comparisons; the tree updates after each operation.",
        alt_text="Binary search tree visualization showing insert search and delete operations.",
        textual_outline=_outline([
            "Insert: compare left/right from root until a null spot is found.",
            "Search: follow comparisons until key is found or null.",
            "Delete leaf: remove node. Delete with two children: replace with inorder successor.",
        ]),
        interaction_mode="step",
        controls=_controls(),
        steps=tuple(steps),
        payload={"family": "bst", "default_speed_ms": 1000},
        renderer="ds_step_player",
    )


# --------------------------- Linked List ---------------------------

def _ll_nodes(values: list[int], active: list[int] | None = None, pointers: dict[str, int] | None = None) -> dict[str, Any]:
    return {"kind":"linked_list","values":values,"active":active or [],"pointers":pointers or {}}


def _linked_list_experience(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    vals = [10, 20, 30, 40]
    steps = [
        VisualStep("ll-start", "Initial linked list", "A singly linked list stores nodes in sequence; each node points to the next.", _ll_nodes(vals, [], {"head":10,"tail":40}),),
        VisualStep("ll-traverse", "Traverse the list", "Traversal visits nodes from head to tail: 10 -> 20 -> 30 -> 40.", _ll_nodes(vals, [10,20,30,40], {"head":10,"current":40}),),
        VisualStep("ll-insert-head", "Insert 5 at head", "Create node 5 and point it to the old head (10). Update head to 5.", _ll_nodes([5]+vals, [5,10], {"head":5}),),
        VisualStep("ll-insert-mid", "Insert 25 after 20", "Find node 20, set 25.next = 20.next (30), then set 20.next = 25. Links change, other nodes stay.", _ll_nodes([5,10,20,25,30,40], [20,25,30], {"current":20}),),
        VisualStep("ll-delete", "Delete 30", "Find node before 30 (25). Set 25.next = 30.next (40). Node 30 is removed from the chain.", _ll_nodes([5,10,20,25,40], [25,40], {"current":25}),),
        VisualStep("ll-final", "Final list", "The list is now 5 -> 10 -> 20 -> 25 -> 40. Each operation preserved pointer integrity.", _ll_nodes([5,10,20,25,40], [], {"head":5,"tail":40}),),
    ]
    return VisualExperienceSpec(
        experience_id="ds-linked-list",
        subject=blueprint.subject,
        topic=blueprint.original_topic,
        kind="html_svg",
        title="Linked list operations",
        caption="Step through linked-list traversal, insertion, and deletion. Arrows show how next pointers change.",
        alt_text="Linked list visualization showing insertion deletion and traversal with pointer changes.",
        textual_outline=_outline([
            "Traverse from head following next pointers.",
            "Insert at head: new node points to old head.",
            "Insert after node: rewire next pointers in order.",
            "Delete: previous.next skips the removed node.",
        ]),
        interaction_mode="step",
        controls=_controls(),
        steps=tuple(steps),
        payload={"family":"linked_list","default_speed_ms":1100},
        renderer="ds_step_player",
    )


# --------------------------- Stack / Queue ---------------------------

def _stack_queue_experience(blueprint: TopicAnalysis, family: str) -> VisualExperienceSpec:
    if family == "stack":
        steps = [
            VisualStep("st-start","Empty stack","Stack is LIFO (Last In, First Out).",{"kind":"stack","values":[],"active":[],"note":"LIFO"}),
            VisualStep("st-push1","Push 10","Push adds 10 to the top.",{"kind":"stack","values":[10],"active":[10],"note":"push(10)"}),
            VisualStep("st-push2","Push 20","Push adds 20 on top of 10.",{"kind":"stack","values":[10,20],"active":[20],"note":"push(20)"}),
            VisualStep("st-push3","Push 30","Push adds 30 on top.",{"kind":"stack","values":[10,20,30],"active":[30],"note":"push(30)"}),
            VisualStep("st-pop1","Pop -> 30","Pop removes and returns the top element (30). Last in, first out.",{"kind":"stack","values":[10,20],"active":[30],"note":"pop() = 30"}),
            VisualStep("st-pop2","Pop -> 20","Next pop returns 20.",{"kind":"stack","values":[10],"active":[20],"note":"pop() = 20"}),
            VisualStep("st-final","Final stack","Stack now contains only 10.",{"kind":"stack","values":[10],"active":[10],"note":"top = 10"}),
        ]
        title = "Stack operations (LIFO)"
        caption = "Push adds to the top; pop removes from the top. The most recently pushed item is removed first (LIFO)."
        outline = _outline(["Push: add element to top.","Pop: remove top element.","LIFO: last in, first out."])
        eid = "ds-stack"
        alt = "Stack visualization showing push and pop operations with LIFO behavior."
    else:
        steps = [
            VisualStep("q-start","Empty queue","Queue is FIFO (First In, First Out).",{"kind":"queue","values":[],"active":[],"note":"FIFO"}),
            VisualStep("q-enq1","Enqueue 10","Enqueue adds 10 at the rear.",{"kind":"queue","values":[10],"active":[10],"note":"enqueue(10)"}),
            VisualStep("q-enq2","Enqueue 20","20 enters at the rear.",{"kind":"queue","values":[10,20],"active":[20],"note":"enqueue(20)"}),
            VisualStep("q-enq3","Enqueue 30","30 enters at the rear.",{"kind":"queue","values":[10,20,30],"active":[30],"note":"enqueue(30)"}),
            VisualStep("q-deq1","Dequeue -> 10","Dequeue removes from the front (10). First in, first out.",{"kind":"queue","values":[20,30],"active":[10],"note":"dequeue() = 10"}),
            VisualStep("q-deq2","Dequeue -> 20","Next dequeue returns 20.",{"kind":"queue","values":[30],"active":[20],"note":"dequeue() = 20"}),
            VisualStep("q-final","Final queue","Queue now contains only 30.",{"kind":"queue","values":[30],"active":[30],"note":"front = 30"}),
        ]
        title = "Queue operations (FIFO)"
        caption = "Enqueue adds to the rear; dequeue removes from the front. The earliest added item is removed first (FIFO)."
        outline = _outline(["Enqueue: add element at rear.","Dequeue: remove element from front.","FIFO: first in, first out."])
        eid = "ds-queue"
        alt = "Queue visualization showing enqueue and dequeue operations with FIFO behavior."
    return VisualExperienceSpec(
        experience_id=eid, subject=blueprint.subject, topic=blueprint.original_topic,
        kind="html_svg", title=title, caption=caption, alt_text=alt, textual_outline=outline,
        interaction_mode="step", controls=_controls(), steps=tuple(steps),
        payload={"family":family,"default_speed_ms":1000}, renderer="ds_step_player",
    )


# --------------------------- Sorting ---------------------------

def _sort_steps_bubble(arr: list[int]) -> list[VisualStep]:
    a = arr[:]
    steps = [VisualStep("sb-start","Initial array","Bubble sort repeatedly compares adjacent elements and swaps them when out of order.",{"kind":"array","values":a[:],"active":[],"note":"Bubble sort"})]
    n = len(a)
    for i in range(n):
        for j in range(0, n-i-1):
            steps.append(VisualStep(f"sb-cmp-{i}-{j}",f"Compare {a[j]} and {a[j+1]}",f"Compare adjacent elements at positions {j} and {j+1}.",{"kind":"array","values":a[:],"active":[j,j+1],"note":"compare"}))
            if a[j] > a[j+1]:
                a[j], a[j+1] = a[j+1], a[j]
                steps.append(VisualStep(f"sb-swap-{i}-{j}",f"Swap {a[j+1]} and {a[j]}",f"{a[j+1]} > {a[j]}, so swap them.",{"kind":"array","values":a[:],"active":[j,j+1],"note":"swap"}))
    steps.append(VisualStep("sb-final","Sorted array","No more swaps needed. Array is sorted.",{"kind":"array","values":a[:],"active":[],"note":"sorted"}))
    return steps


def _sort_steps_selection(arr: list[int]) -> list[VisualStep]:
    a = arr[:]
    steps=[VisualStep("ss-start","Initial array","Selection sort selects the minimum remaining element and places it at the current position.",{"kind":"array","values":a[:],"active":[],"note":"Selection sort"})]
    n=len(a)
    for i in range(n):
        min_i=i
        for j in range(i+1,n):
            steps.append(VisualStep(f"ss-find-{i}-{j}",f"Check index {j} (min so far {a[min_i]})",f"Compare current minimum {a[min_i]} with {a[j]}.",{"kind":"array","values":a[:],"active":[min_i,j],"note":"find minimum"}))
            if a[j] < a[min_i]:
                min_i=j
        if min_i!=i:
            a[i],a[min_i]=a[min_i],a[i]
            steps.append(VisualStep(f"ss-swap-{i}",f"Place {a[i]} at position {i}",f"Swap minimum {a[i]} into position {i}.",{"kind":"array","values":a[:],"active":[i,min_i],"note":"swap"}))
    steps.append(VisualStep("ss-final","Sorted array","Selection sort complete.",{"kind":"array","values":a[:],"active":[],"note":"sorted"}))
    return steps


def _sort_steps_insertion(arr: list[int]) -> list[VisualStep]:
    a=arr[:]
    steps=[VisualStep("si-start","Initial array","Insertion sort builds a sorted prefix by inserting each next element into its correct position.",{"kind":"array","values":a[:],"active":[],"note":"Insertion sort"})]
    for i in range(1,len(a)):
        key=a[i]; j=i-1
        steps.append(VisualStep(f"si-key-{i}",f"Pick key {key}",f"Insert {key} into the sorted left side.",{"kind":"array","values":a[:],"active":[i],"note":f"key={key}"}))
        while j>=0 and a[j]>key:
            a[j+1]=a[j]
            steps.append(VisualStep(f"si-shift-{i}-{j}",f"Shift {a[j]} right",f"{a[j]} > {key}, shift it right.",{"kind":"array","values":a[:],"active":[j,j+1],"note":"shift"}))
            j-=1
        a[j+1]=key
        steps.append(VisualStep(f"si-place-{i}",f"Place {key} at position {j+1}",f"Insert key {key} at its correct position.",{"kind":"array","values":a[:],"active":[j+1],"note":"insert"}))
    steps.append(VisualStep("si-final","Sorted array","Insertion sort complete.",{"kind":"array","values":a[:],"active":[],"note":"sorted"}))
    return steps


def _sorting_experience(blueprint: TopicAnalysis, family: str) -> VisualExperienceSpec:
    arr = [64, 25, 12, 22, 11]
    if family == "selection_sort":
        steps=_sort_steps_selection(arr); title="Selection sort"; eid="ds-selection-sort"
        caption="Selection sort finds the minimum remaining value and swaps it into place. Active elements are highlighted."
        outline=_outline(["Scan unsorted region for minimum.","Swap minimum into current position.","Repeat until sorted."])
    elif family == "insertion_sort":
        steps=_sort_steps_insertion(arr); title="Insertion sort"; eid="ds-insertion-sort"
        caption="Insertion sort inserts each element into the correct position in the sorted prefix."
        outline=_outline(["Take next key.","Shift larger elements right.","Insert key into correct slot."])
    else:
        family="bubble_sort"; steps=_sort_steps_bubble(arr); title="Bubble sort"; eid="ds-bubble-sort"
        caption="Bubble sort compares adjacent elements and swaps them when out of order. Largest values bubble to the end."
        outline=_outline(["Compare adjacent elements.","Swap when out of order.","Repeat passes until sorted."])
    return VisualExperienceSpec(
        experience_id=eid, subject=blueprint.subject, topic=blueprint.original_topic,
        kind="html_svg", title=title, caption=caption,
        alt_text=f"{title} visualization showing comparisons and swaps step by step.",
        textual_outline=outline, interaction_mode="step", controls=_controls(),
        steps=tuple(steps[:60]), payload={"family":family,"default_speed_ms":900}, renderer="ds_step_player",
    )


# --------------------------- Graph traversal ---------------------------

def _graph_experience(blueprint: TopicAnalysis, family: str) -> VisualExperienceSpec:
    # small fixed graph for deterministic teaching
    nodes = ["A","B","C","D","E","F"]
    adj = {"A":["B","C"],"B":["D","E"],"C":["F"],"D":[],"E":["F"],"F":[]}
    positions = {"A":[200,40],"B":[100,130],"C":[300,130],"D":[50,230],"E":[150,230],"F":[300,230]}
    steps: list[VisualStep] = []
    if family == "dfs":
        order=[]; stack=["A"]; visited=set(); seen=set(["A"])
        steps.append(VisualStep("dfs-start","Start DFS at A","Depth-first search uses a stack (or recursion). Push start node A.",{"kind":"graph","nodes":nodes,"adj":adj,"positions":positions,"active":["A"],"visited":[],"frontier":stack[:],"order":[],"note":"stack=[A]"}))
        while stack:
            cur=stack.pop()
            if cur in visited: continue
            visited.add(cur); order.append(cur)
            steps.append(VisualStep(f"dfs-visit-{cur}",f"Visit {cur}",f"Pop {cur} from stack and visit it. Traversal order so far: {', '.join(order)}.",{"kind":"graph","nodes":nodes,"adj":adj,"positions":positions,"active":[cur],"visited":sorted(visited),"frontier":stack[:],"order":order[:],"note":f"stack={stack}"}))
            # push neighbors in reverse for left-to-right visual order
            for nb in reversed(adj[cur]):
                if nb not in visited and nb not in seen:
                    stack.append(nb); seen.add(nb)
            if stack:
                steps.append(VisualStep(f"dfs-stack-{cur}",f"Push neighbors of {cur}",f"Push unvisited neighbors of {cur} onto stack. Stack now: {stack}.",{"kind":"graph","nodes":nodes,"adj":adj,"positions":positions,"active":[cur],"visited":sorted(visited),"frontier":stack[:],"order":order[:],"note":f"stack={stack}"}))
        steps.append(VisualStep("dfs-final","DFS complete",f"DFS traversal order: {', '.join(order)}.",{"kind":"graph","nodes":nodes,"adj":adj,"positions":positions,"active":[],"visited":sorted(visited),"frontier":[],"order":order[:],"note":"complete"}))
        title="Depth-first search (DFS)"; eid="ds-dfs"; caption="DFS explores as deep as possible before backtracking. The stack/frontier shows what will be visited next."
        outline=_outline(["Start at source node.","Pop stack, visit node.","Push unvisited neighbors.","Repeat until stack empty."])
        alt="Graph DFS visualization showing visited nodes and stack frontier."
    else:
        family="bfs"; order=[]; queue=["A"]; visited=set(["A"])
        steps.append(VisualStep("bfs-start","Start BFS at A","Breadth-first search uses a queue. Enqueue start node A.",{"kind":"graph","nodes":nodes,"adj":adj,"positions":positions,"active":["A"],"visited":["A"],"frontier":queue[:],"order":[],"note":"queue=[A]"}))
        while queue:
            cur=queue.pop(0); order.append(cur)
            steps.append(VisualStep(f"bfs-visit-{cur}",f"Visit {cur}",f"Dequeue {cur} and visit it. Traversal order so far: {', '.join(order)}.",{"kind":"graph","nodes":nodes,"adj":adj,"positions":positions,"active":[cur],"visited":sorted(visited),"frontier":queue[:],"order":order[:],"note":f"queue={queue}"}))
            for nb in adj[cur]:
                if nb not in visited:
                    visited.add(nb); queue.append(nb)
            if queue:
                steps.append(VisualStep(f"bfs-queue-{cur}",f"Enqueue neighbors of {cur}",f"Enqueue unvisited neighbors of {cur}. Queue now: {queue}.",{"kind":"graph","nodes":nodes,"adj":adj,"positions":positions,"active":[cur],"visited":sorted(visited),"frontier":queue[:],"order":order[:],"note":f"queue={queue}"}))
        steps.append(VisualStep("bfs-final","BFS complete",f"BFS traversal order: {', '.join(order)}.",{"kind":"graph","nodes":nodes,"adj":adj,"positions":positions,"active":[],"visited":sorted(visited),"frontier":[],"order":order[:],"note":"complete"}))
        title="Breadth-first search (BFS)"; eid="ds-bfs"; caption="BFS explores level by level using a queue. The frontier shows nodes waiting to be visited."
        outline=_outline(["Start at source node.","Dequeue and visit node.","Enqueue unvisited neighbors.","Repeat until queue empty."])
        alt="Graph BFS visualization showing visited nodes and queue frontier."
    return VisualExperienceSpec(
        experience_id=eid, subject=blueprint.subject, topic=blueprint.original_topic,
        kind="html_svg", title=title, caption=caption, alt_text=alt, textual_outline=outline,
        interaction_mode="step", controls=_controls(), steps=tuple(steps), payload={"family":family,"default_speed_ms":1100},
        renderer="ds_step_player",
    )


def _unsupported_experience(blueprint: TopicAnalysis, name: str) -> VisualExperienceSpec:
    return VisualExperienceSpec(
        experience_id="ds-unsupported",
        subject=blueprint.subject,
        topic=blueprint.original_topic,
        kind="fallback_text",
        title=f"Specialized {name} visual not available yet",
        caption=(
            f"This topic was recognized as {name}, but StudyMate does not have a dedicated {name} "
            "animation/step visualizer yet. An unrelated visualization (for example AVL/BST) is not shown."
        ),
        alt_text=f"No specialized {name} visualization available.",
        textual_outline=_outline([
            f"Detected topic family: {name}.",
            "No dedicated specialized visualizer is implemented for this family in this stage.",
            "Use the blueprint structure diagrams/textual outline below for a safe concept overview.",
            "No unrelated AVL/BST/sorting/graph animation is shown.",
        ]),
        interaction_mode="none",
        controls=(),
        steps=(),
        payload={"family": "unsupported", "detected": name},
        renderer="fallback_text",
        fallback_reason=f"unsupported_specialized_family:{name}",
        status="generated",
    )


class DataStructuresEngine:
    """Template-based DS visual engine with deterministic step generation."""

    subject = "Data Structures"

    def supports(self, blueprint: TopicAnalysis) -> bool:
        return self._family(blueprint) is not None

    def plan(self, blueprint: TopicAnalysis) -> list[VisualExperienceSpec]:
        family = self._family(blueprint)
        if family is None:
            return []
        return [self._build(family, blueprint)]

    def _family(self, blueprint: TopicAnalysis) -> str | None:
        original = _norm(blueprint.original_topic)
        topic_text = _norm(f"{blueprint.original_topic} {blueprint.interpreted_topic}")
        full = _blueprint_text(blueprint)

        def unsupported(text: str) -> str | None:
            name = _detect_unsupported_ds(text)
            return f"unsupported:{name}" if name else None

        def pick(text: str, *, allow_broad: bool = False) -> str | None:
            # Known unsupported specialized DS families must never map to AVL/BST/etc.
            uns = unsupported(text)
            if uns:
                return uns

            has_avl = _contains_any(text, "avl tree", "avl balancing", "avl rotation", "avl insert", "avl deletion")
            has_avl = has_avl or _has_token(text, "avl")
            has_balance_factor = _contains_any(text, "balance factor")
            has_rotation = _contains_any(text, "rotation", "rotations")
            has_self_balancing = _contains_any(text, "self-balancing", "self balancing", "height-balanced", "height balanced")
            is_red_black = _contains_any(text, "red-black", "red black")
            is_bst = _contains_any(text, "binary search tree") or _has_token(text, "bst")
            is_linked_list = _contains_any(text, "linked list", "singly linked", "doubly linked", "node pointer")
            is_stack = _contains_any(text, "stack") or _contains_any(text, "lifo", "push and pop", "push/pop")
            is_queue = _contains_any(text, "queue") or _contains_any(text, "fifo", "enqueue", "dequeue")
            is_graph = _contains_any(text, "graph traversal", "graph search", "breadth-first", "depth-first", "breadth first", "depth first") or _has_token(text, "bfs", "dfs")
            is_sort = _contains_any(text, "sort", "sorting")

            # AVL: explicit AVL signals, or balancing-rotation signals for a generic BST/tree context (not red-black).
            if has_avl:
                return "avl"
            if not is_red_black and (has_balance_factor or (has_rotation and (is_bst or has_self_balancing or _contains_any(text, "binary tree")))):
                return "avl"
            if not is_red_black and has_self_balancing and is_bst and _contains_any(text, "balanc"):
                return "avl"

            # BST (only explicit BST naming; do not classify generic "tree").
            if is_bst and not has_avl:
                return "bst"

            # Linear structures
            if is_linked_list:
                return "linked_list"
            # Avoid false positives: "queue"/"stack" words are explicit enough.
            if is_stack and not is_queue:
                return "stack"
            if is_queue and not is_stack:
                return "queue"
            if is_stack:
                return "stack"
            if is_queue:
                return "queue"

            # Sorting (must be sort-specific)
            if is_sort:
                if _contains_any(text, "bubble sort"):
                    return "bubble_sort"
                if _contains_any(text, "selection sort"):
                    return "selection_sort"
                if _contains_any(text, "insertion sort"):
                    return "insertion_sort"
                if _contains_any(text, "merge sort", "quick sort", "heap sort", "sorting algorithm", "sort algorithm", "sorting"):
                    return "bubble_sort"
                # "sort" mentioned but unclear which one; use bubble as safe deterministic demo only when clearly sorting topic.
                if _contains_any(text, " sort"):
                    return "bubble_sort"

            # Graph traversal (distinguish BFS/DFS)
            if is_graph or _contains_any(text, "graph"):
                if _contains_any(text, "depth-first", "depth first") or _has_token(text, "dfs"):
                    return "dfs"
                if _contains_any(text, "breadth-first", "breadth first") or _has_token(text, "bfs"):
                    return "bfs"
                if _contains_any(text, "graph traversal", "graph search"):
                    # ambiguous graph traversal -> bfs as safe deterministic default only when clearly graph traversal
                    return "bfs"

            # Conservative broad fallback only when explicitly a BST and no unsupported family was detected.
            if allow_broad and is_bst:
                return "bst"
            return None

        # Prefer original topic. Use interpreted/full text only for unsupported-family detection,
        # not for selecting a specialized supported visual (avoids blueprint-boilerplate misclassification).
        return pick(original) or unsupported(topic_text) or unsupported(full)

    def _build(self, family: str, blueprint: TopicAnalysis) -> VisualExperienceSpec:
        if family.startswith("unsupported:"):
            name = family.split(":", 1)[1]
            return _unsupported_experience(blueprint, name)
        if family == "avl":
            return _avl_experience(blueprint)
        if family == "bst":
            return _bst_experience(blueprint)
        if family == "linked_list":
            return _linked_list_experience(blueprint)
        if family == "stack":
            return _stack_queue_experience(blueprint, "stack")
        if family == "queue":
            return _stack_queue_experience(blueprint, "queue")
        if family in {"bubble_sort", "selection_sort", "insertion_sort"}:
            return _sorting_experience(blueprint, family)
        if family in {"bfs", "dfs"}:
            return _graph_experience(blueprint, family)
        return _unsupported_experience(blueprint, "this Data Structures topic")
