"""Software Engineering visual engine (Phase 6).

Diagram-first engine: process flows, requirements views, UML class / sequence
diagrams, architecture layers, testing levels, and version-control flows. Every
scene is server-rendered HTML/SVG with a textual outline; no external libraries.
"""

from __future__ import annotations

from studymate.analysis.models import TopicAnalysis
from studymate.visualization.engines.common import (
    contains_any,
    norm,
    outline,
    scene_experience,
    step,
    unsupported_experience,
    unsupported_family,
)
from studymate.visualization.engines.scene import (
    BLUE_DARK,
    EDGE,
    LINE,
    MUTED,
    PANEL,
    PANEL_2,
    SKY,
    LIME,
    arrow,
    box,
    callout,
    chain,
    git_branch,
    hub,
    multiline,
    pills,
    pyramid,
    sequence_diagram,
    svg,
    table,
    text,
    timeline,
    uml_class,
)
from studymate.visualization.models import VisualExperienceSpec, VisualStep

_UNSUPPORTED: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Formal Methods / Model Checking", ("formal verification", "model checking", "theorem proving", "tla+", "coq proof")),
    ("Safety-Critical Certification", ("do-178c", "iso 26262", "iec 61508", "safety certification", "certification evidence")),
    ("Cloud / Kubernetes Deployment", ("kubernetes", "k8s", "docker swarm", "helm chart", "terraform", "cloud deployment")),
    ("Compiler Construction", ("compiler construction", "lexical analysis", "parser generator", "code generation phase")),
    ("Reverse Engineering / Binary Analysis", ("reverse engineering", "binary analysis", "disassembly", "malware analysis")),
)

_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("version_control", ("version control", "git", "branch", "merge", "commit", "pull request", "code review", "collaboration workflow")),
    ("testing", ("testing", "quality assurance", " unit test", "integration test", "system test", "acceptance test", "tdd", "test-driven", "regression test", "test case", "black box", "white box")),
    ("requirements", ("requirement", "elicitation", "user story", "srs", "functional", "non-functional", "stakeholder need")),
    ("sequence", ("sequence diagram",)),
    ("use_case", ("use case", "usecase")),
    ("uml", ("uml", "class diagram", "object diagram", "activity diagram")),
    ("pattern", ("design pattern", "strategy pattern", "observer pattern", "factory pattern", "singleton", "adapter pattern", "mvc pattern")),
    ("design", ("design principle", "solid", "architecture", "layered", "mvc", "coupling", "cohesion", "modular", "software design")),
    ("maintenance", ("maintenance", "refactor", "technical debt", "legacy system")),
    ("metrics", ("software metric", "cyclomatic", "lines of code", "defect density", "measure software")),
    ("project", ("project management", "risk management", "estimation", "gantt", "critical path", "sprint planning", "project schedule")),
    ("agile", ("agile", "scrum", "sprint", "kanban", "devops", "iterative development", "incremental development")),
    ("sdlc", ("sdlc", "software development life cycle", "software lifecycle", "software life cycle", "waterfall", "development phases", "phases of software")),
)


def _exp(
    blueprint: TopicAnalysis,
    *,
    family: str,
    title: str,
    caption: str,
    alt: str,
    steps: list[VisualStep],
    lines: tuple[str, ...],
    speed_ms: int = 1300,
) -> VisualExperienceSpec:
    return scene_experience(
        blueprint,
        experience_id=f"se-{family}",
        title=title,
        caption=caption,
        alt_text=alt,
        outline_text=outline(lines),
        steps=steps,
        family=family,
        speed_ms=speed_ms,
    )


def _class_diagram(active: int) -> str:
    width, height = 760, 360
    parts = []
    order, order_h = uml_class(
        40, 46, 210, "Order",
        ["- id: int", "- total: money"],
        ["+ addItem(item)", "+ total(): money"],
        active=active in {0, 3},
    )
    item, item_h = uml_class(
        275, 196, 210, "OrderItem",
        ["- product: str", "- quantity: int"],
        ["+ subtotal(): money"],
        active=active in {1, 3},
    )
    customer, customer_h = uml_class(
        510, 46, 210, "Customer",
        ["- name: str", "- email: str"],
        ["+ placeOrder(): Order"],
        active=active in {2, 3},
    )
    parts.extend([order, item, customer])
    # Customer places Order
    parts.append(arrow(510, 96, 250, 96, color=LIME if active in {2, 3} else EDGE, width=2.4 if active in {2, 3} else 1.6))
    parts.append(text(380, 84, "places  1..*", size=10.5, fill=LIME if active in {2, 3} else MUTED))
    # Order contains OrderItem
    parts.append(arrow(145, 46 + order_h, 330, 196, color=LIME if active in {1, 3} else EDGE, width=2.4 if active in {1, 3} else 1.6))
    parts.append(text(215, 176, "contains  1..*", size=10.5, fill=LIME if active in {1, 3} else MUTED))
    parts.append(text(380, 330, "Class boxes list data (attributes) and behaviour (methods).", size=11, fill=MUTED))
    return svg(width, height, "".join(parts), "UML class diagram")


def _strategy_diagram(active: int) -> str:
    width, height = 760, 330
    parts = []
    context, ctx_h = uml_class(
        40, 110, 190, "Checkout",
        ["- strategy: Pricing"],
        ["+ setStrategy(s)", "+ total(): money"],
        active=active == 0,
    )
    strategy, strategy_h = uml_class(
        300, 46, 210, "Pricing (interface)",
        [],
        ["+ price(order): money"],
        active=active in {0, 1},
        accent=SKY,
    )
    standard, std_h = uml_class(
        570, 40, 165, "StandardPricing",
        [],
        ["+ price(order)"],
        active=active == 2,
    )
    discount, disc_h = uml_class(
        570, 190, 165, "DiscountPricing",
        [],
        ["+ price(order)"],
        active=active == 3,
    )
    parts.extend([context, strategy, standard, discount])
    parts.append(arrow(230, 150, 300, 110, color=LIME if active == 0 else EDGE, width=2.4 if active == 0 else 1.6))
    parts.append(text(262, 140, "delegates", size=10.5, fill=MUTED))
    parts.append(arrow(510, 100, 570, 90, color=SKY if active in {1, 2} else EDGE, width=2.2 if active in {1, 2} else 1.4))
    parts.append(arrow(510, 120, 570, 220, color=SKY if active in {1, 3} else EDGE, width=2.2 if active in {1, 3} else 1.4))
    parts.append(text(380, 300, "Context depends on the interface, not on concrete classes (open/closed principle).", size=11, fill=MUTED))
    return svg(width, height, "".join(parts), "strategy pattern class diagram")


def _sdlc(blueprint: TopicAnalysis, *, agile: bool) -> VisualExperienceSpec:
    if agile:
        phases = [
            {"title": "Product backlog", "subtitle": "ordered work items"},
            {"title": "Sprint planning", "subtitle": "select a short increment"},
            {"title": "Design and build", "subtitle": "daily collaboration"},
            {"title": "Review", "subtitle": "demonstrate working software"},
            {"title": "Retrospective", "subtitle": "improve the process"},
        ]
        steps = [
            step(
                f"se-agile-{i}",
                item["title"],
                explanation,
                html=timeline([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=LIME),
                note="Iteration",
                legend="One sprint is a short, repeatable cycle. The next sprint starts from the updated backlog.",
            )
            for i, (item, explanation) in enumerate(
                zip(
                    phases,
                    [
                        "A backlog keeps work visible and ordered by value. It replaces a single frozen specification.",
                        "The team selects a realistic slice for one sprint instead of planning the whole system up front.",
                        "Short cycles allow feedback while the design and code are still easy to change.",
                        "A review checks working software against the sprint goal and gathers stakeholder feedback.",
                        "The retrospective improves how the team works, not just what it builds.",
                    ],
                )
            )
        ]
        return _exp(
            blueprint,
            family="agile",
            title="Agile / Scrum sprint cycle",
            caption=(
                "Agile development delivers software in short increments. This sprint cycle shows the "
                "repeating planning, build, review, and improvement loop; it is a model, not a rule that every team follows."
            ),
            alt="Timeline of an agile sprint cycle from backlog to retrospective.",
            steps=steps,
            lines=(
                "Agile favours short feedback loops over one large delivery.",
                "A sprint is a time-boxed increment with a clear goal.",
                "Review checks the product; retrospective checks the process.",
                "Requirements are refined continuously instead of frozen once.",
            ),
        )

    phases = [
        {"title": "Requirements", "subtitle": "what the system must do"},
        {"title": "Design", "subtitle": "how it will be structured"},
        {"title": "Implementation", "subtitle": "build and unit test"},
        {"title": "Testing", "subtitle": "verify against requirements"},
        {"title": "Deployment", "subtitle": "release into use"},
        {"title": "Maintenance", "subtitle": "fix, adapt, improve"},
    ]
    explanations = [
        "Requirements capture stakeholder needs and constraints. Ambiguity here becomes expensive later.",
        "Design turns requirements into structure: components, interfaces, data, and technology choices.",
        "Implementation writes the code. Unit tests give fast feedback on small pieces.",
        "System and acceptance testing check integration and fitness for purpose, not only individual functions.",
        "Deployment moves the tested build into the target environment with configuration and rollback plans.",
        "Maintenance covers corrective fixes, adaptation to change, improvement, and prevention of future defects.",
    ]
    steps = [
        step(
            f"se-sdlc-{i}",
            phase["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i),
            legend="The highlighted phase is active. Real projects may overlap phases or iterate.",
        )
        for i, (phase, explanation) in enumerate(zip(phases, explanations))
    ]
    return _exp(
        blueprint,
        family="sdlc",
        title="Software development life cycle (waterfall-style view)",
        caption=(
            "The life cycle runs from requirements to maintenance. This linear view is useful for seeing "
            "phase responsibilities, but most real projects revisit phases through iteration and feedback."
        ),
        alt="Six-phase software development life cycle shown as a process chain.",
        steps=steps,
        lines=(
            "Each phase has a distinct responsibility and deliverable.",
            "Testing compares the built system with the agreed requirements.",
            "Maintenance is a long-running phase, not an afterthought.",
            "Waterfall is one model; agile and hybrid models iterate.",
        ),
    )


def _requirements(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Elicit", "subtitle": "interviews, observation, workshops"},
        {"title": "Analyse", "subtitle": "resolve conflicts and gaps"},
        {"title": "Specify", "subtitle": "write testable requirements"},
        {"title": "Validate", "subtitle": "confirm with stakeholders"},
    ]
    steps = [
        step(
            "se-req-0",
            "Elicit needs from stakeholders",
            "Requirements start with evidence from the people who use, pay for, or are affected by the system.",
            html=hub(
                "Requirements",
                ["Users", "Customers", "Developers", "Testers", "Regulators"],
                active=-1,
            ),
            legend="Different stakeholders reveal different needs; conflicts are expected and must be resolved.",
        ),
        step(
            "se-req-1",
            "Turn needs into a specification",
            "Elicited needs are analysed, prioritised, and written so they can be checked.",
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], 2),
            legend="A requirement is only usable when someone can test whether the system satisfies it.",
        ),
        step(
            "se-req-2",
            "Functional vs non-functional",
            "Functional requirements describe behaviour. Non-functional requirements describe quality attributes such as speed, security, and availability.",
            html=table(
                ["Type", "Question", "Example"],
                [
                    ["Functional", "What must it do?", "A student can reset a password."],
                    ["Non-functional", "How well must it do it?", "Password reset completes in under 2 seconds."],
                    ["Constraint", "What limits the solution?", "Must run on the university's existing server."],
                ],
                highlight=0,
            ),
            note="Behaviour vs quality",
            legend="Non-functional requirements are still requirements: they need measurable targets.",
        ),
        step(
            "se-req-3",
            "Check requirement quality",
            "A good requirement is clear, testable, traceable, and free of design decisions that belong elsewhere.",
            html=table(
                ["Quality", "What to check"],
                [
                    ["Clear", "One meaning; no vague words such as 'fast' or 'user-friendly'."],
                    ["Testable", "An acceptance check can prove it is met."],
                    ["Traceable", "It links to a stakeholder need and later to design and tests."],
                    ["Consistent", "It does not contradict another requirement."],
                ],
            )
            + callout("Validation", "Walk through the specification with stakeholders before design or coding begins."),
            legend="Changing a requirement late is cheaper than discovering the misunderstanding after release.",
        ),
        step(
            "se-req-4",
            "User story format",
            "A user story keeps the need human-centred: role, goal, and benefit. Acceptance criteria make it testable.",
            html=pills([("As a student", SKY), ("I want to reset my password", LIME), ("so that I can regain access", "#c4b5fd")])
            + callout(
                "Acceptance criteria",
                "Given a registered email, when the reset link is requested, then a single-use link is sent within 2 minutes.",
                tone="good",
            ),
            legend="The story is a conversation starter, not a replacement for acceptance criteria.",
        ),
    ]
    return _exp(
        blueprint,
        family="requirements",
        title="Requirements engineering flow",
        caption=(
            "Requirements move from elicitation to a validated, testable specification. "
            "The table separates functional behaviour from measurable quality attributes."
        ),
        alt="Requirements process, stakeholder map, functional and non-functional requirement table, and user story.",
        steps=steps,
        lines=(
            "Elicitation gathers evidence from stakeholders.",
            "Analysis resolves conflicts and missing information.",
            "A specification must be testable and traceable.",
            "Functional requirements state behaviour; non-functional requirements state quality.",
        ),
    )


def _uml(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "se-uml-0",
            "A class bundles data and behaviour",
            "The Order class owns its identity and total, and exposes methods that operate on that data.",
            html=_class_diagram(0),
            legend="In UML, - marks private members and + marks public members.",
        ),
        step(
            "se-uml-1",
            "Attributes describe state",
            "OrderItem stores the product and quantity needed to compute a subtotal.",
            html=_class_diagram(1),
            legend="Attributes are typed data; methods are operations the object can perform.",
        ),
        step(
            "se-uml-2",
            "Associations describe relationships",
            "A Customer places Orders. The label and multiplicity explain who relates to whom and how many objects participate.",
            html=_class_diagram(2),
            legend="Read a relationship label in the direction of the arrow or association name.",
        ),
        step(
            "se-uml-3",
            "Read the whole diagram",
            "The diagram is a model: it shows structure, not the order in which code runs. A sequence diagram is used for message order.",
            html=_class_diagram(3)
            + callout(
                "Modelling caution",
                "A class diagram should match the code or the intended design. Do not add relationships the requirements do not support.",
                tone="warn",
            ),
            legend="Composition (filled diamond) means the part cannot outlive the whole in this model.",
        ),
    ]
    return _exp(
        blueprint,
        family="uml",
        title="UML class diagram: orders and customers",
        caption=(
            "A small class diagram shows classes, their members, and associations. "
            "It models structure; behaviour over time belongs in a sequence or activity diagram."
        ),
        alt="UML class diagram with Order, OrderItem, and Customer classes and their relationships.",
        steps=steps,
        lines=(
            "A class has a name, attributes, and methods.",
            "Visibility markers show public and private members.",
            "Associations connect related classes.",
            "Multiplicity says how many instances participate.",
        ),
    )


def _sequence(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    participants = ["Student", "Portal", "Database"]
    messages = [
        {"from": 0, "to": 1, "label": "request transcript"},
        {"from": 1, "to": 2, "label": "fetch record"},
        {"from": 2, "to": 1, "label": "record data"},
        {"from": 1, "to": 0, "label": "transcript"},
    ]
    steps = [
        step(
            "se-seq-0",
            "Set up the participants",
            "Lifelines show the objects that take part. Time runs downward, so position on the page is not the same as hierarchy.",
            html=sequence_diagram(participants, messages, active=-1),
            legend="Each vertical dashed line is one participant's lifeline.",
        ),
        *[
            step(
                f"se-seq-{i + 1}",
                message["label"].capitalize(),
                explanation,
                html=sequence_diagram(participants, messages, active=i),
                legend="The highlighted arrow is the current message. Arrows return when a response flows back.",
            )
            for i, (message, explanation) in enumerate(
                zip(
                    messages,
                    [
                        "The Student asks the Portal for a transcript. The request is the first message.",
                        "The Portal asks the Database for the stored record.",
                        "The Database returns data to the Portal; the dashed or returning arrow represents a response.",
                        "The Portal formats and returns the transcript to the Student.",
                    ],
                )
            )
        ],
    ]
    return _exp(
        blueprint,
        family="sequence",
        title="UML sequence diagram: transcript request",
        caption=(
            "A sequence diagram shows ordered messages between participants. "
            "Read it top to bottom; each arrow is one call or return."
        ),
        alt="Sequence diagram with Student, Portal, and Database lifelines.",
        steps=steps,
        lines=(
            "Participants are listed across the top.",
            "Time runs down the page.",
            "Each arrow is a message from one participant to another.",
            "Return arrows show responses, not new requests.",
        ),
    )


def _use_case(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    actors = ["Student", "Librarian", "Administrator", "Payment gateway", "Catalogue"]
    steps = [
        step(
            f"se-usecase-{i}",
            f"{actor} interacts with the system",
            explanation,
            html=hub("Library system", actors, active=i, height=380),
            legend="An actor is a role, not necessarily a person. A system can also be an actor.",
        )
        for i, (actor, explanation) in enumerate(
            [
                ("Student", "The Student is a primary actor: they borrow, return, and search for books."),
                ("Librarian", "The Librarian manages loans, reservations, and member records."),
                ("Administrator", "The Administrator manages access, policy, and system configuration."),
                ("Payment gateway", "An external system can be an actor when it exchanges messages with the system."),
                ("Catalogue", "The Catalogue supplies book metadata used by search and display."),
            ]
        )
    ]
    return _exp(
        blueprint,
        family="use_case",
        title="Use case view: actors around a library system",
        caption=(
            "A use case view names the actors outside the system and the services they need. "
            "It defines scope and interactions, not internal class structure."
        ),
        alt="Hub-and-spoke use case view of actors around a library system.",
        steps=steps,
        lines=(
            "Actors sit outside the system boundary.",
            "A use case is a goal the actor wants to achieve.",
            "External systems can be actors.",
            "Use cases do not specify implementation details.",
        ),
    )


def _design(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "se-design-0",
            "Separate responsibilities into layers",
            "Layered architecture groups code by responsibility and controls which layer may depend on which.",
            html=chain(
                [
                    {"title": "Presentation", "subtitle": "UI and input validation"},
                    {"title": "Application", "subtitle": "use-case coordination"},
                    {"title": "Domain", "subtitle": "business rules"},
                    {"title": "Data", "subtitle": "storage and external services"},
                ],
                0,
            ),
            legend="Dependencies should point inward; a lower layer should not know about the UI.",
        ),
        step(
            "se-design-1",
            "Keep dependencies pointing inward",
            "The domain model stays independent of frameworks so business rules can be tested and reused.",
            html=chain(
                [
                    {"title": "Presentation", "subtitle": "UI and input validation"},
                    {"title": "Application", "subtitle": "use-case coordination"},
                    {"title": "Domain", "subtitle": "business rules"},
                    {"title": "Data", "subtitle": "storage and external services"},
                ],
                2,
            )
            + callout("Dependency rule", "Source-code dependencies point toward stable business rules, not toward volatile frameworks.", tone="good"),
            legend="Framework and database details belong at the edges.",
        ),
        step(
            "se-design-2",
            "SOLID principles at a glance",
            "SOLID is a set of design heuristics, not a checklist to apply blindly. Each principle reduces a specific kind of rigidity.",
            html=table(
                ["Principle", "Idea"],
                [
                    ["Single responsibility", "One reason to change per module."],
                    ["Open/closed", "Extend behaviour without editing stable code."],
                    ["Liskov substitution", "Subtypes must honour the supertype contract."],
                    ["Interface segregation", "Small, role-specific interfaces."],
                    ["Dependency inversion", "Depend on abstractions, not details."],
                ],
                highlight=0,
                dense=True,
            ),
            legend="Apply a principle when it removes a real problem; do not add abstraction for its own sake.",
        ),
        step(
            "se-design-3",
            "Coupling and cohesion",
            "Good design lowers coupling between modules and raises cohesion inside a module.",
            html=table(
                ["Property", "Prefer", "Why"],
                [
                    ["Coupling", "Low", "A change in one module should not ripple through many others."],
                    ["Cohesion", "High", "Related responsibilities belong together."],
                    ["Abstraction", "Purposeful", "An interface should hide a real variation point."],
                ],
                highlight=0,
            )
            + callout("Trade-off", "Too much abstraction can be as costly as none. Design for the change you can justify.", tone="warn"),
            legend="These are directional goals, not absolute scores.",
        ),
    ]
    return _exp(
        blueprint,
        family="design",
        title="Software design: layers, SOLID, and coupling",
        caption=(
            "Design principles guide structure. The layered view shows dependency direction; "
            "SOLID and coupling/cohesion give concrete checks on module boundaries."
        ),
        alt="Layered architecture and tables of SOLID principles and coupling/cohesion.",
        steps=steps,
        lines=(
            "Layers group responsibilities.",
            "Dependencies should point toward stable business rules.",
            "SOLID principles target specific kinds of rigidity.",
            "Prefer low coupling and high cohesion.",
        ),
    )


def _pattern(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "se-pattern-0",
            "The context delegates pricing",
            "Checkout holds a Pricing interface and asks it to compute a total. It does not contain every pricing rule itself.",
            html=_strategy_diagram(0),
            legend="Read the arrow as 'uses' or 'delegates to'.",
        ),
        step(
            "se-pattern-1",
            "Program to an interface",
            "The interface names the operation that varies. Concrete strategies decide how it is performed.",
            html=_strategy_diagram(1),
            legend="The interface is the seam that allows new behaviour without editing Checkout.",
        ),
        step(
            "se-pattern-2",
            "Add a concrete strategy",
            "StandardPricing is one implementation. A new rule can be added as another class.",
            html=_strategy_diagram(2),
            legend="Concrete classes are interchangeable at runtime.",
        ),
        step(
            "se-pattern-3",
            "Swap behaviour at runtime",
            "DiscountPricing implements the same interface, so Checkout does not need to know which concrete rule is active.",
            html=_strategy_diagram(3)
            + callout("Open/closed in practice", "You extend behaviour by adding a strategy, not by editing the context.", tone="good"),
            legend="The pattern trades one extra interface for easier extension.",
        ),
    ]
    return _exp(
        blueprint,
        family="pattern",
        title="Strategy design pattern",
        caption=(
            "The Strategy pattern puts a varying algorithm behind a common interface. "
            "The context delegates instead of hard-coding each variation."
        ),
        alt="Strategy pattern class diagram with Checkout, Pricing, and two concrete pricing classes.",
        steps=steps,
        lines=(
            "Identify the behaviour that varies.",
            "Define an interface for that behaviour.",
            "Implement concrete strategies.",
            "Let the context delegate to an injected strategy.",
        ),
    )


def _testing(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    levels = [
        {"title": "Acceptance tests", "subtitle": "fewest, business-facing"},
        {"title": "System tests", "subtitle": "whole-system behaviour"},
        {"title": "Integration tests", "subtitle": "boundaries between parts"},
        {"title": "Unit tests", "subtitle": "most numerous, fastest"},
    ]
    steps = [
        step(
            f"se-test-{i}",
            level["title"],
            explanation,
            html=pyramid("test levels", levels, active=i, accent=SKY),
            legend="Lower levels are cheaper and faster; higher levels give more confidence about whole-system behaviour.",
        )
        for i, (level, explanation) in enumerate(
            zip(
                levels,
                [
                    "Acceptance tests check whether the system satisfies agreed user needs. They are relatively few and business-facing.",
                    "System tests exercise the integrated product against end-to-end requirements.",
                    "Integration tests target the boundaries where modules, databases, or services meet.",
                    "Unit tests are fast, numerous, and isolate a small unit of behaviour.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "se-test-4",
            "A test case has structure",
            "A useful test case is repeatable and states its expected result, not only its inputs.",
            html=table(
                ["Field", "Example"],
                [
                    ["Precondition", "The user is registered and logged out."],
                    ["Input", "Registered email address."],
                    ["Action", "Request a password reset."],
                    ["Expected result", "A single-use reset link is sent once."],
                ],
                highlight=3,
            ),
            legend="Without an expected result, a test cannot fail meaningfully.",
        )
    )
    steps.append(
        step(
            "se-test-5",
            "Test-driven development cycle",
            "TDD alternates a failing test, the smallest passing implementation, and a refactor that keeps tests green.",
            html=chain(
                [
                    {"title": "Red", "subtitle": "write a failing test"},
                    {"title": "Green", "subtitle": "make the smallest change that passes"},
                    {"title": "Refactor", "subtitle": "improve design, keep tests green"},
                ],
                0,
                box_h=82,
            ),
            note="Repeat",
            legend="The cycle is short: minutes, not days. Refactoring without green tests is not TDD.",
        )
    )
    return _exp(
        blueprint,
        family="testing",
        title="Testing levels and the TDD cycle",
        caption=(
            "The test pyramid shows the balance between fast unit tests and broad acceptance tests. "
            "A test case needs an expected result, and TDD turns that expectation into a design loop."
        ),
        alt="Test pyramid, a test case table, and the red-green-refactor cycle.",
        steps=steps,
        lines=(
            "Unit tests are fast and numerous.",
            "Integration tests check boundaries.",
            "System and acceptance tests check whole-system fitness.",
            "TDD cycles through red, green, and refactor.",
        ),
    )


def _version_control(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    details = [
        ("Start from main", "Create a branch from a known-good main line so experimental work does not destabilise it."),
        ("Create a feature branch", "A short-lived branch isolates one change and keeps review focused."),
        ("Commit changes", "Small, coherent commits make intent reviewable and reversible."),
        ("Open for review", "A pull request invites review and automated checks before integration."),
        ("Merge back to main", "After checks pass, merge the reviewed branch and delete it when no longer needed."),
    ]
    steps = [
        step(
            f"se-vcs-{i}",
            title,
            explanation,
            html=git_branch(i),
            legend="Circles are commits. The highlighted set shows the current working step.",
            note="Review before merge" if i == 3 else "",
        )
        for i, (title, explanation) in enumerate(details)
    ]
    steps.append(
        step(
            "se-vcs-5",
            "Resolve conflicts deliberately",
            "A merge conflict means two changes touched the same lines. Resolve it by understanding both intents, then run tests again.",
            html=callout(
                "Conflict rule",
                "Never accept 'ours' or 'theirs' blindly. Read the combined change and verify behaviour with tests.",
                tone="warn",
            )
            + table(
                ["Term", "Meaning"],
                [
                    ["Commit", "A snapshot with a message and parent history."],
                    ["Branch", "A movable pointer to a commit."],
                    ["Merge", "Combine histories, preserving both parents."],
                    ["Pull request", "A review and integration request."],
                ],
            ),
            legend="Version control records history; it does not replace review or testing.",
        )
    )
    return _exp(
        blueprint,
        family="version_control",
        title="Branch, commit, review, merge",
        caption=(
            "A short-lived feature branch keeps main stable. Commits record intent, review catches problems early, "
            "and the merge integrates only after checks pass."
        ),
        alt="Git branch graph and a table of version-control terms.",
        steps=steps,
        lines=(
            "Branch from main for one focused change.",
            "Commit small, coherent units of work.",
            "Review and automated checks happen before merge.",
            "Resolve conflicts by understanding both changes.",
        ),
    )


def _maintenance(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    kinds = [
        {"title": "Corrective", "subtitle": "fix defects found in use"},
        {"title": "Adaptive", "subtitle": "respond to environment change"},
        {"title": "Perfective", "subtitle": "improve performance or maintainability"},
        {"title": "Preventive", "subtitle": "reduce future failure risk"},
    ]
    steps = [
        step(
            f"se-maint-{i}",
            item["title"] + " maintenance",
            explanation,
            html=chain(kinds, i, box_h=82),
            legend="The categories overlap in practice; the label describes the main intent of the change.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                kinds,
                [
                    "Corrective maintenance repairs defects discovered after release. It should also remove the cause, not only the symptom.",
                    "Adaptive maintenance responds to new operating systems, libraries, regulations, or business rules.",
                    "Perfective maintenance improves qualities such as speed, clarity, or usability without changing required behaviour.",
                    "Preventive maintenance reduces future risk through refactoring, dependency updates, and better tests.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "se-maint-4",
            "Technical debt is a trade-off",
            "A shortcut can be rational now and expensive later. Debt is managed by recording it and paying it down deliberately.",
            html=table(
                ["Signal", "Possible response"],
                [
                    ["Repeated bug fixes in one area", "Add tests and refactor the unstable boundary."],
                    ["Slow onboarding", "Improve documentation and simplify structure."],
                    ["Fragile releases", "Automate checks and reduce batch size."],
                ],
                highlight=0,
            )
            + callout("Maintenance mindset", "A change is not complete until its effect on existing behaviour is verified.", tone="good"),
            legend="Technical debt is not an excuse for avoiding design; it is a decision to be tracked.",
        )
    )
    return _exp(
        blueprint,
        family="maintenance",
        title="Software maintenance and technical debt",
        caption=(
            "Maintenance is a long-running phase with four common intents. "
            "Technical debt records deliberate trade-offs so they can be repaid rather than forgotten."
        ),
        alt="Process chain of corrective, adaptive, perfective, and preventive maintenance.",
        steps=steps,
        lines=(
            "Corrective maintenance fixes defects.",
            "Adaptive maintenance responds to environment change.",
            "Perfective maintenance improves quality.",
            "Preventive maintenance reduces future risk.",
        ),
    )


def _project(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Initiation", "subtitle": "scope and feasibility"},
        {"title": "Planning", "subtitle": "schedule, budget, risks"},
        {"title": "Execution", "subtitle": "build and coordinate"},
        {"title": "Monitoring", "subtitle": "track variance and quality"},
        {"title": "Closure", "subtitle": "handover and lessons learned"},
    ]
    steps = [
        step(
            f"se-proj-{i}",
            item["title"],
            explanation,
            html=timeline([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=SKY),
            legend="Project phases can overlap; monitoring runs alongside execution.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Initiation defines the problem, scope, and whether the project is feasible.",
                    "Planning turns scope into a schedule, budget, quality plan, and risk register.",
                    "Execution produces deliverables and coordinates people and dependencies.",
                    "Monitoring compares actual progress with the plan and corrects course.",
                    "Closure hands over the product, records lessons, and releases resources.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "se-proj-5",
            "Risk is probability times impact",
            "A risk register names uncertainty, estimates likelihood and impact, and assigns a response owner.",
            html=table(
                ["Risk", "Likelihood", "Impact", "Response"],
                [
                    ["Key developer unavailable", "Medium", "High", "Pair on critical modules; document decisions."],
                    ["Requirement changes late", "High", "Medium", "Short increments; change control."],
                    ["Test environment delayed", "Medium", "High", "Early environment booking; fallback image."],
                ],
                highlight=0,
            ),
            legend="A risk without an owner and a response is only a worry.",
        )
    )
    return _exp(
        blueprint,
        family="project",
        title="Project phases and risk register",
        caption=(
            "Project management coordinates scope, schedule, quality, and risk. "
            "The risk register turns uncertainty into named responses with owners."
        ),
        alt="Project phase timeline and a risk register table.",
        steps=steps,
        lines=(
            "Initiation confirms scope and feasibility.",
            "Planning defines schedule, budget, and risks.",
            "Execution and monitoring run together.",
            "Closure hands over and records lessons.",
        ),
    )


def _metrics(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "se-metrics-0",
            "Measure what the team can act on",
            "A metric is useful only if it informs a decision. Vanity metrics look impressive but do not change behaviour.",
            html=table(
                ["Metric", "Direction", "Caution"],
                [
                    ["Cohesion", "Higher is usually better", "Do not split one concept into artificial modules."],
                    ["Coupling", "Lower is usually better", "Some coordination is unavoidable."],
                    ["Cyclomatic complexity", "Lower is usually better", "Complex domain rules can still be clear."],
                    ["Defect density", "Lower is usually better", "Compare like-for-like modules only."],
                ],
                highlight=0,
            ),
            legend="No single metric proves quality. Use several signals and inspect the code.",
        ),
        step(
            "se-metrics-1",
            "Interpret complexity with context",
            "A high complexity score flags a place to inspect; it does not automatically prove bad design.",
            html=callout(
                "Goodhart's law",
                "When a measure becomes a target, people optimise the measure instead of the goal. Pair metrics with review.",
                tone="warn",
            )
            + table(
                ["Question", "Why it matters"],
                [
                    ["Can a new team member explain it?", "Readability is part of maintainability."],
                    ["Is it tested?", "A simple untested module is still risky."],
                    ["Does it change often?", "Complexity in stable code costs less."],
                ],
            ),
            legend="Use metrics to start a conversation, not to rank people.",
        ),
    ]
    return _exp(
        blueprint,
        family="metrics",
        title="Software metrics and interpretation",
        caption=(
            "Metrics such as cohesion, coupling, and cyclomatic complexity are diagnostic signals. "
            "They support review but cannot replace judgement or tests."
        ),
        alt="Table of software metrics with direction and caution, and interpretation guidance.",
        steps=steps,
        lines=(
            "A metric must inform a decision.",
            "Cohesion is usually better high; coupling is usually better low.",
            "Complexity flags investigation, not automatic failure.",
            "Pair metrics with code review and tests.",
        ),
    )


_BUILDERS = {
    "sdlc": lambda bp: _sdlc(bp, agile=False),
    "agile": lambda bp: _sdlc(bp, agile=True),
    "requirements": _requirements,
    "uml": _uml,
    "sequence": _sequence,
    "use_case": _use_case,
    "design": _design,
    "pattern": _pattern,
    "testing": _testing,
    "version_control": _version_control,
    "maintenance": _maintenance,
    "project": _project,
    "metrics": _metrics,
}


class SoftwareEngineeringEngine:
    """Diagram-first engine for Software Engineering topics."""

    subject = "Software Engineering"

    def supports(self, blueprint: TopicAnalysis) -> bool:
        return self._family(blueprint) is not None

    def plan(self, blueprint: TopicAnalysis) -> list[VisualExperienceSpec]:
        family = self._family(blueprint)
        if family is None:
            return []
        if family.startswith("unsupported:"):
            name = family.split(":", 1)[1]
            return [
                unsupported_experience(
                    blueprint,
                    family=name,
                    guidance=(
                        "This engine covers SDLC and agile flow, requirements, UML structure and sequence diagrams, "
                        "design principles and patterns, testing, version control, maintenance, project management, and metrics."
                    ),
                )
            ]
        return [_BUILDERS[family](blueprint)]

    def _family(self, blueprint: TopicAnalysis) -> str | None:
        original = norm(blueprint.original_topic)
        unsupported = unsupported_family(original, _UNSUPPORTED)
        if unsupported:
            return unsupported
        if not original:
            return None
        for family, needles in _FAMILIES:
            if contains_any(original, *needles):
                return family
        return None


__all__ = ["SoftwareEngineeringEngine"]
