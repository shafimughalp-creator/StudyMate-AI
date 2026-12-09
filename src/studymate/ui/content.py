"""Static UI content for StudyMate AI."""

from __future__ import annotations

# Lightweight typographic icons (inline SVG is stripped by st.html sanitising).
ICON_BOOK = '<span class="glyph">≡</span>'
ICON_SEARCH = '<span class="glyph">◎</span>'
ICON_DIAGRAM = '<span class="glyph">◇</span>'
ICON_CODE = '<span class="glyph glyph-code">&lt;/&gt;</span>'
ICON_SIGMA = '<span class="glyph">Σ</span>'
ICON_EXAM = '<span class="glyph">✓</span>'
ICON_QUESTION = '<span class="glyph">?</span>'
ICON_DOWNLOAD = '<span class="glyph">↓</span>'

FEATURES = [
    (
        "Comprehensive Study Notes",
        "Structured notes that move from first principles to exam-ready summaries.",
        ICON_BOOK,
    ),
    (
        "Automatic Academic Research",
        "Grounded references gathered from free scholarly sources.",
        ICON_SEARCH,
    ),
    (
        "Original Academic Diagrams",
        "Flowcharts, trees and concept maps built for the topic.",
        ICON_DIAGRAM,
    ),
    (
        "Practical Examples",
        "Worked examples that show how the concept is used.",
        ICON_CODE,
    ),
    (
        "Mathematical Explanations",
        "Step-by-step derivations and clear formula breakdowns.",
        ICON_SIGMA,
    ),
    (
        "Examination Preparation",
        "Key points, likely questions and focused revision notes.",
        ICON_EXAM,
    ),
    (
        "FAQs and Viva Questions",
        "Anticipate common oral-exam and viva questions.",
        ICON_QUESTION,
    ),
    (
        "Downloadable PDF and DOCX",
        "Export complete notes for offline study and printing.",
        ICON_DOWNLOAD,
    ),
]

SAMPLES: dict[str, dict[str, object]] = {
    "Programming for AI": {
        "topic": "Python Functions",
        "summary": (
            "A function is a reusable block of code that performs a specific "
            "task. Functions let you name a piece of logic, pass data into it, "
            "and return a result without repeating yourself."
        ),
        "points": [
            "Define a function with def and call it by name.",
            "Parameters pass data in; return sends a result back out.",
            "Default and keyword arguments make calls flexible and readable.",
        ],
        "example": (
            "def average(values):\n"
            "    return sum(values) / len(values)\n\n"
            "scores = [70, 82, 91]\n"
            "print(average(scores))  # 81.0"
        ),
        "exam": (
            "Be ready to explain parameters vs arguments, local vs global "
            "scope, and how return differs from print."
        ),
    },
    "Software Engineering": {
        "topic": "Software Development Life Cycle",
        "summary": (
            "The software development life cycle (SDLC) is the structured "
            "process of planning, building, testing, deploying, and maintaining "
            "a software system."
        ),
        "points": [
            "Core phases: requirements, design, implementation, testing, deployment, maintenance.",
            "Iterative models repeat phases in short cycles with feedback.",
            "Each phase should produce a reviewable artifact.",
        ],
        "example": (
            "Requirements: users need secure login.\n"
            "Design: authentication flow and data model.\n"
            "Build -> Test -> Deploy -> Monitor."
        ),
        "exam": (
            "Compare waterfall and agile, and justify a model for a project "
            "with changing requirements."
        ),
    },
    "Computer Assembly": {
        "topic": "Motherboard and CPU Installation",
        "summary": (
            "The motherboard is the central circuit board that connects the "
            "components. The CPU is seated in its socket with careful alignment "
            "and a correctly mounted cooler."
        ),
        "points": [
            "Match the CPU socket and chipset before installation.",
            "Lift the socket lever, align the triangle marker, and seat the CPU gently.",
            "Apply thermal paste and mount the cooler evenly.",
        ],
        "example": (
            "1. Power off and ground yourself.\n"
            "2. Align the CPU notch with the socket.\n"
            "3. Lock the lever, add paste, mount the cooler."
        ),
        "exam": (
            "Know common socket types, alignment markers, thermal paste "
            "application, and anti-static precautions."
        ),
    },
    "Professional Practices": {
        "topic": "Professional Ethics",
        "summary": (
            "Professional ethics is the set of principles that guide responsible "
            "conduct in a profession, especially when technical decisions affect "
            "other people."
        ),
        "points": [
            "Act with integrity and honesty.",
            "Protect confidentiality and avoid conflicts of interest.",
            "Respect users, colleagues, and the wider society.",
        ],
        "example": (
            "A developer finds a privacy bug before release.\n"
            "Ethical response: report it, limit data exposure,\n"
            "and fix it before shipping."
        ),
        "exam": (
            "Use a short scenario, name the principle at stake, and explain the "
            "responsible action."
        ),
    },
    "Civics and Economy": {
        "topic": "Basic Economic Principles",
        "summary": (
            "Economics studies how people and societies allocate scarce "
            "resources among competing wants. The core ideas explain everyday "
            "choices as well as national policy."
        ),
        "points": [
            "Scarcity forces choices and trade-offs.",
            "Opportunity cost is the value of the next best alternative.",
            "Supply and demand shape prices in markets.",
        ],
        "example": (
            "A student chooses university over a full-time job.\n"
            "Opportunity cost: the salary and experience given up."
        ),
        "exam": (
            "Define scarcity, opportunity cost, and demand, then apply them to "
            "a short real-world scenario."
        ),
    },
    "Data Structures": {
        "topic": "Binary Search Tree",
        "summary": (
            "A binary search tree (BST) is a binary tree where every node in the "
            "left subtree is smaller and every node in the right subtree is "
            "larger than its parent. This ordering makes search efficient."
        ),
        "points": [
            "Search, insert and delete run in O(h) time, where h is the height.",
            "In-order traversal visits nodes in sorted order.",
            "A skewed tree degrades to O(n); balanced trees keep operations fast.",
        ],
        "example": (
            "          8\n"
            "        /   \\\n"
            "       3     10\n"
            "      / \\      \\\n"
            "     1   6      14\n\n"
            "In-order: 1, 3, 6, 8, 10, 14"
        ),
        "exam": (
            "Expect questions on insertion order, traversal output, and the "
            "worst-case complexity of an unbalanced tree."
        ),
    },
}
