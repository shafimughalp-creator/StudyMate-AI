"""Professional Practices visual engine (Phase 6).

Basic educational visuals: decision frameworks, principle maps, escalation
flows, and comparison tables. This engine does not give legal, medical, or
financial advice, and it never presents a jurisdiction-specific procedure as
general truth.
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
    LIME,
    SKY,
    AMBER,
    VIOLET,
    callout,
    chain,
    hub,
    pills,
    table,
    timeline,
)
from studymate.visualization.models import VisualExperienceSpec, VisualStep

_UNSUPPORTED: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Jurisdiction-Specific Legal Advice", ("legal advice", "sue my employer", "court procedure", "litigation strategy", "immigration advice", "specific statute")),
    ("Tax or Financial Advice", ("tax calculation", "tax return advice", "investment advice", "financial advice")),
    ("Clinical Ethics Protocol", ("clinical ethics", "medical ethics protocol", "end-of-life protocol", "clinical trial approval")),
    ("Formal Disciplinary Procedure", ("disciplinary hearing procedure", "grievance procedure steps", "employment tribunal")),
)

_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("conduct", ("code of conduct", "code of ethics", "professional responsibility", "professionalism", "professional body", "accountability")),
    ("ip", ("intellectual property", "copyright", "patent", "trademark", "plagiarism", "licence", "license", "open source", "trade secret", "authorship", "citation ethics")),
    ("privacy", ("privacy", "confidentiality", "personal data", "gdpr", "consent", "data protection", "data breach", "anonymity")),
    ("safety", ("health and safety", "workplace safety", "risk assessment", "hazard", "hierarchy of controls")),
    ("communication", ("communication", "teamwork", "collaboration", "conflict", "negotiation", "stakeholder", "report writing", "presentation", "meeting", "feedback")),
    ("workplace", ("harassment", "discrimination", "diversity", "inclusion", "whistleblow", "workplace bullying", "bullying", "equal opportunity")),
    ("legal", ("law", "legal", "legislation", "contract", "liability", "negligence", "compliance", "regulation", "statutory", "court", "duty of care")),
    ("cpd", ("continuing professional development", "cpd", "lifelong learning", "competence", "certification", "training", "mentoring")),
    ("quality", ("quality assurance", "quality standard", "iso", "audit", "governance", "accreditation")),
    ("sustainability", ("sustainability", "environment", "social responsibility", "csr", "triple bottom line", "ethical sourcing", "climate")),
    ("ethics", ("ethic", "moral", "integrity", "values", "dilemma", "professional judgement", "professional judgment")),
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
) -> VisualExperienceSpec:
    return scene_experience(
        blueprint,
        experience_id=f"pp-{family}",
        title=title,
        caption=caption,
        alt_text=alt,
        outline_text=outline(lines),
        steps=steps,
        family=family,
        speed_ms=1400,
    )


def _ethics(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Recognise the issue", "subtitle": "name the ethical question"},
        {"title": "Gather facts", "subtitle": "separate evidence from assumption"},
        {"title": "Identify stakeholders", "subtitle": "who is affected and how"},
        {"title": "Evaluate options", "subtitle": "consequences, duties, fairness"},
        {"title": "Decide and act", "subtitle": "choose and explain the reason"},
        {"title": "Reflect", "subtitle": "review the outcome and process"},
    ]
    steps = [
        step(
            f"pp-ethics-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i),
            legend="A framework structures reasoning; it does not remove the need for judgement.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "An ethical issue often begins as discomfort or a conflict between values. Naming it makes the decision discussable.",
                    "Separate known facts from assumptions. Missing facts are a reason to pause, not to guess.",
                    "List the people and groups affected, including those without power in the room.",
                    "Compare options using more than one lens: likely consequences, duties, fairness, and professional character.",
                    "State the decision and the reason. Accountability includes being able to explain the reasoning.",
                    "After acting, review the outcome. Reflection turns experience into better future judgement.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "pp-ethics-6",
            "Use more than one ethical lens",
            "Different lenses can reveal different concerns. A defensible decision usually survives more than one test.",
            html=table(
                ["Lens", "Question"],
                [
                    ["Consequences", "What benefits and harms are likely, and for whom?"],
                    ["Duties", "Which promises, rules, or professional obligations apply?"],
                    ["Fairness", "Would I accept this treatment if roles were reversed?"],
                    ["Character", "What would a person of integrity do here?"],
                ],
                highlight=0,
            )
            + callout("No algorithm", "A framework supports judgement; it cannot decide for you.", tone="info"),
            legend="Conflicting lenses are a signal to slow down and explain the trade-off.",
        )
    )
    return _exp(
        blueprint,
        family="ethics",
        title="Ethical decision-making framework",
        caption=(
            "A practical ethics framework moves from recognising an issue to reflecting on the outcome. "
            "The lenses are prompts for reasoning, not a scoring formula."
        ),
        alt="Six-step ethical decision framework and a table of ethical lenses.",
        steps=steps,
        lines=(
            "Name the ethical question before choosing a solution.",
            "Separate facts from assumptions.",
            "Consider everyone affected.",
            "Explain the reason for the decision.",
            "Review the outcome afterwards.",
        ),
    )


def _conduct(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    pillars = ["Integrity", "Competence", "Confidentiality", "Respect", "Accountability"]
    explanations = [
        "Integrity means honesty about evidence, limits, and conflicts of interest.",
        "Competence means working within your knowledge and updating it when the task demands more.",
        "Confidentiality means protecting information you are trusted with, including who may access it.",
        "Respect means treating colleagues, clients, and affected communities as ends, not obstacles.",
        "Accountability means owning decisions, documenting them, and correcting mistakes openly.",
    ]
    steps = [
        step(
            f"pp-conduct-{i}",
            pillar,
            explanation,
            html=hub("Professional practice", pillars, active=i, height=380),
            legend="A code of conduct turns broad values into expected behaviour.",
        )
        for i, (pillar, explanation) in enumerate(zip(pillars, explanations))
    ]
    steps.append(
        step(
            "pp-conduct-5",
            "From principle to behaviour",
            "A code is useful when it changes what you do in a concrete situation.",
            html=table(
                ["Situation", "Conduct question"],
                [
                    ["A deadline is at risk", "What will I tell the client, and when?"],
                    ["I lack a skill", "Who is competent to review or take over?"],
                    ["I see a possible breach", "What is the safe reporting channel?"],
                    ["I have a conflict of interest", "Have I disclosed it and stepped back?"],
                ],
                highlight=2,
            ),
            legend="When a code is silent, use the principles and seek advice.",
        )
    )
    return _exp(
        blueprint,
        family="conduct",
        title="Code of conduct: five professional pillars",
        caption=(
            "A code of conduct translates professional values into expectations. "
            "The pillars are broad; the final table shows how they become concrete questions."
        ),
        alt="Hub diagram of five professional conduct pillars and a table of concrete conduct questions.",
        steps=steps,
        lines=(
            "Codes make professional expectations explicit.",
            "Integrity covers honesty and conflicts of interest.",
            "Competence includes knowing your limits.",
            "Confidentiality is about authorised access, not secrecy for its own sake.",
            "Accountability includes correcting mistakes.",
        ),
    )


def _ip(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "pp-ip-0",
            "Four common forms of intellectual property",
            "Different forms protect different things. The same work can involve more than one form.",
            html=table(
                ["Form", "Protects", "Typical focus"],
                [
                    ["Copyright", "Expression fixed in a medium", "Books, code, music, images"],
                    ["Patent", "A new, useful, non-obvious invention", "Processes, machines, compositions"],
                    ["Trademark", "A sign that identifies a source", "Names, logos, slogans"],
                    ["Trade secret", "Confidential valuable information", "Formulas, algorithms, business data"],
                ],
                highlight=0,
                dense=True,
            ),
            legend="This is an educational overview, not legal advice. Terms and durations vary by jurisdiction.",
        ),
        step(
            "pp-ip-1",
            "Plagiarism is an attribution failure",
            "Plagiarism is presenting someone else's work or ideas as your own. Copyright infringement and plagiarism can overlap, but they are not the same issue.",
            html=table(
                ["Practice", "Why it matters"],
                [
                    ["Quote and cite", "Shows the source and separates your contribution."],
                    ["Paraphrase with citation", "Changing words does not remove the debt to the source."],
                    ["Keep a source record", "Makes accurate citation possible later."],
                    ["Check licence terms", "Reuse may be allowed only under conditions."],
                ],
                highlight=0,
            )
            + callout("Common trap", "Self-plagiarism can occur when previously submitted work is reused without disclosure.", tone="warn"),
            legend="Citation is a professional habit, not a formatting ritual.",
        ),
        step(
            "pp-ip-2",
            "Licences grant permission",
            "A licence states what others may do with your work. Open-source licences are built on copyright, not outside it.",
            html=pills([("All rights reserved", AMBER), ("Permissive", LIME), ("Copyleft", SKY), ("Public domain", VIOLET)])
            + table(
                ["Question", "Check"],
                [
                    ["Can I reuse it commercially?", "Read the licence, not the project description."],
                    ["Must I share changes?", "Copyleft licences may require it."],
                    ["Must I keep notices?", "Attribution and notice requirements often apply."],
                ],
            ),
            legend="When a licence is unclear, ask the rights holder before reuse.",
        ),
    ]
    return _exp(
        blueprint,
        family="ip",
        title="Intellectual property and plagiarism",
        caption=(
            "Copyright, patents, trademarks, and trade secrets protect different things. "
            "Plagiarism is about honest attribution; reuse also depends on licence terms."
        ),
        alt="Table comparing copyright, patent, trademark, and trade secret, plus plagiarism and licence guidance.",
        steps=steps,
        lines=(
            "Different IP forms protect different subject matter.",
            "Plagiarism is presenting others' work as your own.",
            "Citation does not automatically grant reuse rights.",
            "A licence defines permitted use.",
        ),
    )


def _privacy(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Collect", "subtitle": "minimum necessary"},
        {"title": "Use", "subtitle": "stated purpose only"},
        {"title": "Store", "subtitle": "secure and access-controlled"},
        {"title": "Share", "subtitle": "lawful and disclosed"},
        {"title": "Retain", "subtitle": "no longer than needed"},
        {"title": "Dispose", "subtitle": "secure deletion"},
    ]
    steps = [
        step(
            f"pp-privacy-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=SKY),
            legend="Privacy is a lifecycle property; a secure database alone does not make collection fair.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Collect only personal data the task genuinely needs. Extra data creates extra risk.",
                    "Use data for the purpose you disclosed. A new purpose may require new consent or a new legal basis.",
                    "Protect stored data with access control, encryption where appropriate, and logging.",
                    "Share only with authorised recipients and under clear agreements.",
                    "Set retention limits. Keeping data forever increases breach impact.",
                    "Dispose of data securely when it is no longer needed.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "pp-privacy-6",
            "Privacy principles to check",
            "These are widely used principles, not a substitute for local law or your organisation's policy.",
            html=table(
                ["Principle", "Practical check"],
                [
                    ["Lawfulness and fairness", "Is there a valid basis and would the person expect this?"],
                    ["Purpose limitation", "Is the use compatible with the stated purpose?"],
                    ["Data minimisation", "Can we achieve the task with less data?"],
                    ["Accuracy", "How are errors corrected?"],
                    ["Security", "Who can access it, and how is access logged?"],
                ],
                highlight=2,
                dense=True,
            ),
            legend="A data protection impact assessment may be required for high-risk processing.",
        )
    )
    return _exp(
        blueprint,
        family="privacy",
        title="Personal data lifecycle and privacy principles",
        caption=(
            "Privacy protection runs across the whole data lifecycle, from collection to disposal. "
            "The principles turn into practical checks on purpose, minimisation, access, and retention."
        ),
        alt="Data lifecycle chain from collection to disposal and a table of privacy principles.",
        steps=steps,
        lines=(
            "Collect the minimum data needed.",
            "Use it only for a disclosed purpose.",
            "Protect access and storage.",
            "Share only under clear authority.",
            "Retain no longer than necessary.",
        ),
    )


def _legal(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Identify", "subtitle": "which obligation applies"},
        {"title": "Assess", "subtitle": "risk and impact"},
        {"title": "Consult", "subtitle": "qualified advice when needed"},
        {"title": "Document", "subtitle": "decisions and evidence"},
        {"title": "Comply", "subtitle": "implement controls"},
        {"title": "Review", "subtitle": "monitor change"},
    ]
    steps = [
        step(
            f"pp-legal-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=AMBER),
            legend="This is a general compliance process, not jurisdiction-specific legal advice.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Start by identifying the legal or regulatory obligations that apply to the activity.",
                    "Assess likelihood and impact of non-compliance, including effects on people.",
                    "Consult a qualified professional when the issue is outside your competence.",
                    "Record the decision, the evidence relied on, and the owner. Documentation supports accountability.",
                    "Implement the required controls and make responsibilities explicit.",
                    "Laws, standards, and business activities change; schedule review rather than assuming permanent compliance.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "pp-legal-6",
            "Core legal concepts",
            "These concepts recur in professional work, but their precise meaning depends on jurisdiction and contract.",
            html=table(
                ["Concept", "Working idea"],
                [
                    ["Contract", "A legally enforceable agreement with offer, acceptance, and consideration."],
                    ["Liability", "Legal responsibility for a loss or breach."],
                    ["Negligence", "Failure to take reasonable care where a duty is owed."],
                    ["Compliance", "Meeting applicable laws, regulations, and standards."],
                    ["Duty of care", "An obligation to avoid foreseeable harm."],
                ],
                highlight=0,
                dense=True,
            )
            + callout("Scope note", "Do not treat a general explanation as advice for a specific dispute.", tone="warn"),
            legend="When consequences are significant, escalate to a qualified adviser.",
        )
    )
    return _exp(
        blueprint,
        family="legal",
        title="Professional compliance cycle",
        caption=(
            "Compliance is an ongoing cycle: identify obligations, assess risk, consult, document, act, and review. "
            "The concepts table is an educational overview, not legal advice."
        ),
        alt="Six-step compliance cycle and a table of core legal concepts.",
        steps=steps,
        lines=(
            "Identify the obligations that apply.",
            "Assess risk and impact.",
            "Consult qualified advice when needed.",
            "Document decisions and evidence.",
            "Review as law and work change.",
        ),
    )


def _communication(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Sender", "subtitle": "purpose and audience"},
        {"title": "Encode", "subtitle": "choose words and structure"},
        {"title": "Channel", "subtitle": "match medium to message"},
        {"title": "Decode", "subtitle": "receiver interprets"},
        {"title": "Feedback", "subtitle": "check understanding"},
    ]
    steps = [
        step(
            f"pp-comm-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, box_h=78),
            legend="Noise and assumptions can distort the message at any stage.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Clarify the purpose and who needs the message before writing or speaking.",
                    "Choose structure and language the audience can decode. Precision is part of respect.",
                    "Match the channel to urgency, sensitivity, and the need for a record.",
                    "The receiver interprets through their own context; ambiguity is normal and must be checked.",
                    "Feedback closes the loop. Ask a question rather than assuming the message landed.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "pp-comm-5",
            "Stakeholder communication",
            "Different stakeholders need different levels of detail and different decisions from you.",
            html=hub("Project", ["Client", "Team", "Manager", "Users", "Regulator"], active=-1, height=360),
            legend="Map who needs what decision, by when, and in what format.",
        )
    )
    return _exp(
        blueprint,
        family="communication",
        title="Professional communication process",
        caption=(
            "Communication is a loop: purpose, encoding, channel, interpretation, and feedback. "
            "Stakeholder mapping clarifies who needs which message."
        ),
        alt="Communication process chain and stakeholder hub.",
        steps=steps,
        lines=(
            "Start with purpose and audience.",
            "Choose a channel that fits the message.",
            "Assume interpretation can differ.",
            "Use feedback to confirm understanding.",
            "Map stakeholder information needs.",
        ),
    )


def _workplace(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Raise the concern", "subtitle": "facts, not rumours"},
        {"title": "Use the right channel", "subtitle": "manager, HR, or ethics line"},
        {"title": "Cooperation", "subtitle": "provide evidence, protect confidentiality"},
        {"title": "Investigation", "subtitle": "impartial and documented"},
        {"title": "Outcome", "subtitle": "action and support"},
        {"title": "Review", "subtitle": "prevent recurrence"},
    ]
    steps = [
        step(
            f"pp-work-{i}",
            item["title"],
            explanation,
            html=timeline([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=AMBER),
            legend="Follow your organisation's policy and local law; this is a general pattern.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Describe what happened, when, and who was affected. Separate observation from interpretation.",
                    "Use the designated reporting channel. A trusted manager is not always the right channel if they are involved.",
                    "Cooperate with the process and avoid spreading unnecessary detail.",
                    "An impartial investigation gathers evidence and gives affected people a chance to respond.",
                    "The outcome should include action, support, and a record of the decision.",
                    "Review whether policy or culture contributed, not only whether an individual was at fault.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "pp-work-6",
            "Respectful workplace behaviours",
            "Inclusion is built through repeated ordinary behaviour, not a one-off statement.",
            html=table(
                ["Do", "Avoid"],
                [
                    ["Give credit and speak from evidence.", "Jokes that target a group or person."],
                    ["Check assumptions before judging.", "Excluding someone from relevant information."],
                    ["Listen and allow challenge.", "Retaliating against a good-faith report."],
                    ["Disclose conflicts of interest.", "Using a position for personal advantage."],
                ],
                highlight=0,
            )
            + callout("Speak up early", "Small disrespectful behaviours often escalate when unchallenged.", tone="warn"),
            legend="Policies matter, but everyday conduct determines whether people feel safe.",
        )
    )
    return _exp(
        blueprint,
        family="workplace",
        title="Respectful workplace and escalation",
        caption=(
            "A fair escalation path records the concern, uses an appropriate channel, investigates impartially, "
            "and reviews prevention. The behaviours table shows everyday inclusion in practice."
        ),
        alt="Escalation timeline and a do/avoid table of respectful workplace behaviours.",
        steps=steps,
        lines=(
            "Raise concerns with facts rather than rumours.",
            "Use the designated reporting channel.",
            "Investigation should be impartial and documented.",
            "Outcomes include action and support.",
            "Review prevention, not only blame.",
        ),
    )


def _safety(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Identify", "subtitle": "hazards and affected people"},
        {"title": "Assess", "subtitle": "likelihood and severity"},
        {"title": "Control", "subtitle": "remove, reduce, protect"},
        {"title": "Record", "subtitle": "decisions and responsibilities"},
        {"title": "Review", "subtitle": "monitor and improve"},
    ]
    steps = [
        step(
            f"pp-safety-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=AMBER),
            legend="A risk assessment is a living document, not a one-time form.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Identify what could cause harm and who could be affected, including visitors and contractors.",
                    "Assess likelihood and severity. A high-severity risk needs control even if it seems unlikely.",
                    "Apply controls in order of effectiveness: eliminate, substitute, engineer, administrate, then use protective equipment.",
                    "Record the assessment, controls, owners, and review date.",
                    "Review after incidents, changes, or at a scheduled interval.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "pp-safety-5",
            "Hierarchy of controls",
            "Controls higher in the hierarchy are generally more reliable because they depend less on individual behaviour.",
            html=table(
                ["Control", "Example"],
                [
                    ["Eliminate", "Remove the hazardous task or substance."],
                    ["Substitute", "Use a safer alternative."],
                    ["Engineering", "Guards, ventilation, interlocks."],
                    ["Administrative", "Training, rotation, procedures."],
                    ["PPE", "Gloves, goggles, hearing protection."],
                ],
                highlight=2,
                dense=True,
            ),
            legend="PPE is important but is the last line of defence, not the first.",
        )
    )
    return _exp(
        blueprint,
        family="safety",
        title="Workplace risk assessment",
        caption=(
            "Risk assessment identifies hazards, estimates risk, applies controls, records decisions, and reviews. "
            "The hierarchy of controls explains why engineering controls usually beat procedure alone."
        ),
        alt="Risk assessment chain and a hierarchy of controls table.",
        steps=steps,
        lines=(
            "Identify hazards and affected people.",
            "Assess likelihood and severity.",
            "Prefer elimination and engineering controls.",
            "Record owners and review dates.",
            "Review after change or incident.",
        ),
    )


def _cpd(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Assess", "subtitle": "current competence and gaps"},
        {"title": "Plan", "subtitle": "specific learning goals"},
        {"title": "Learn", "subtitle": "courses, practice, mentoring"},
        {"title": "Apply", "subtitle": "use it in real work"},
        {"title": "Reflect", "subtitle": "what changed and what next"},
        {"title": "Record", "subtitle": "evidence for review"},
    ]
    steps = [
        step(
            f"pp-cpd-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=SKY),
            legend="CPD is a cycle; reflection should change the next plan.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Assess the competence the role actually requires, not only the training offered.",
                    "Set specific, achievable goals with a deadline and evidence of completion.",
                    "Choose learning that fits the gap: formal course, deliberate practice, reading, or mentoring.",
                    "Apply the learning in real work so it becomes capability, not only knowledge.",
                    "Reflect on what worked, what did not, and what gap remains.",
                    "Record evidence so competence is demonstrable at review or certification time.",
                ],
            )
        )
    ]
    return _exp(
        blueprint,
        family="cpd",
        title="Continuing professional development cycle",
        caption=(
            "CPD links competence assessment to planned learning, application, reflection, and evidence. "
            "It is a continuous cycle rather than a one-off training event."
        ),
        alt="Six-step continuing professional development cycle.",
        steps=steps,
        lines=(
            "Assess the competence the role requires.",
            "Plan specific learning goals.",
            "Apply learning in real work.",
            "Reflect and record evidence.",
            "Repeat the cycle as the role changes.",
        ),
    )


def _quality(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Plan", "subtitle": "objectives and process"},
        {"title": "Do", "subtitle": "implement the plan"},
        {"title": "Check", "subtitle": "measure and audit"},
        {"title": "Act", "subtitle": "standardise or correct"},
    ]
    steps = [
        step(
            f"pp-quality-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, box_h=86),
            legend="PDCA is a learning loop; 'Act' feeds the next 'Plan'.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Plan sets measurable quality objectives and the process to achieve them.",
                    "Do implements the process on a small enough scale to learn from.",
                    "Check compares results with objectives using evidence, not opinion.",
                    "Act standardises what worked or corrects what did not, then repeats the cycle.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "pp-quality-4",
            "Governance makes quality durable",
            "Clear ownership, review, and escalation keep quality from depending on individual heroics.",
            html=table(
                ["Element", "Question"],
                [
                    ["Ownership", "Who is accountable for this process?"],
                    ["Standard", "Which standard or policy applies?"],
                    ["Evidence", "What record proves the process was followed?"],
                    ["Review", "When is the process audited or updated?"],
                ],
                highlight=0,
            )
            + callout("Audit is not blame", "The purpose is to find system weaknesses and improve them.", tone="good"),
            legend="Quality assurance is process-focused; quality control checks outputs.",
        )
    )
    return _exp(
        blueprint,
        family="quality",
        title="Plan-Do-Check-Act and quality governance",
        caption=(
            "PDCA turns quality into a repeatable improvement loop. Governance assigns ownership, standards, evidence, and review."
        ),
        alt="Plan-Do-Check-Act chain and a quality governance table.",
        steps=steps,
        lines=(
            "Plan measurable quality objectives.",
            "Do implement the process.",
            "Check results against evidence.",
            "Act to standardise or correct.",
            "Governance keeps the loop running.",
        ),
    )


def _sustainability(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    pillars = ["People", "Planet", "Profit"]
    steps = [
        step(
            f"pp-sustain-{i}",
            pillar,
            explanation,
            html=hub("Sustainable practice", pillars, active=i, height=330),
            legend="The triple bottom line asks for performance on all three dimensions, not one at the expense of others.",
        )
        for i, (pillar, explanation) in enumerate(
            [
                ("People", "Social performance includes fair work, safety, community impact, and respect for rights."),
                ("Planet", "Environmental performance includes resource use, emissions, waste, and biodiversity impact."),
                ("Profit", "Economic performance includes long-term viability, not only short-term accounting profit."),
            ]
        )
    ]
    steps.append(
        step(
            "pp-sustain-3",
            "From principle to practice",
            "Sustainability claims should be specific, measured, and honest about trade-offs.",
            html=table(
                ["Practice", "Question"],
                [
                    ["Measure", "Which impacts are material and how are they tracked?"],
                    ["Reduce", "Can the impact be designed out rather than offset?"],
                    ["Disclose", "Is the claim specific and verifiable?"],
                    ["Review", "Are trade-offs between pillars made explicit?"],
                ],
                highlight=0,
            )
            + callout("Avoid greenwashing", "A vague claim without evidence damages trust and can mislead stakeholders.", tone="warn"),
            legend="Materiality decides which impacts deserve the most attention.",
        )
    )
    return _exp(
        blueprint,
        family="sustainability",
        title="Triple bottom line: people, planet, profit",
        caption=(
            "Sustainable professional practice balances social, environmental, and economic performance. "
            "Credible claims are specific, measured, and transparent about trade-offs."
        ),
        alt="Hub diagram of people, planet, and profit, plus a practice table.",
        steps=steps,
        lines=(
            "Sustainability has social, environmental, and economic dimensions.",
            "Material impacts deserve the most attention.",
            "Design out harm before offsetting it.",
            "Claims should be specific and verifiable.",
        ),
    )


_BUILDERS = {
    "ethics": _ethics,
    "conduct": _conduct,
    "ip": _ip,
    "privacy": _privacy,
    "legal": _legal,
    "communication": _communication,
    "workplace": _workplace,
    "safety": _safety,
    "cpd": _cpd,
    "quality": _quality,
    "sustainability": _sustainability,
}


class ProfessionalPracticesEngine:
    """Basic educational visuals for professional practice topics."""

    subject = "Professional Practices"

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
                        "This engine provides general educational frameworks for ethics, conduct, law and compliance, "
                        "intellectual property, privacy, communication, workplace behaviour, safety, CPD, quality, and sustainability."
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


__all__ = ["ProfessionalPracticesEngine"]
