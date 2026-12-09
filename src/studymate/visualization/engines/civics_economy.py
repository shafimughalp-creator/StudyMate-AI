"""Civics and Economy visual engine (Phase 6).

Basic educational visuals: branch diagrams, process flows, comparison tables,
and clearly-labelled illustrative charts. No live statistics are claimed and no
forecast or investment advice is produced.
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
    AMBER,
    LIME,
    ROSE,
    SKY,
    TEAL,
    VIOLET,
    bar_chart,
    callout,
    chain,
    hub,
    line_chart,
    table,
    timeline,
)
from studymate.visualization.models import VisualExperienceSpec, VisualStep

_UNSUPPORTED: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Econometric Modelling / Forecasting", ("econometric", "regression analysis", "forecasting model", "time-series forecast", "causal inference model")),
    ("Investment or Trading Advice", ("investment advice", "stock market prediction", "share price prediction", "crypto trading", "trading strategy", "portfolio allocation")),
    ("Live Statistical Claim", ("current inflation rate", "today's exchange rate", "latest gdp figures", "current unemployment rate")),
)

_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("branches", ("three branches", "separation of powers", "checks and balances", "executive", "legislature", "judiciary", "parliament", "congress", "government structure", "branches of government")),
    ("lawmaking", ("how a bill", "bill becomes law", "lawmaking", "legislation process", "statute", "act of parliament", "law making")),
    ("elections", ("election", "voting", "voter", "ballot", "electoral", "campaign", "political party", "democracy")),
    ("constitution", ("constitution", "constitutional", "fundamental rights", "bill of rights", "rule of law", "amendment", "federalism", "citizenship")),
    ("market_structures", ("market structure", "perfect competition", "monopoly", "oligopoly", "monopolistic competition", "competition policy")),
    ("supply_demand", ("supply and demand", "demand curve", "supply curve", "equilibrium price", "price mechanism", "elasticity", "demand and supply")),
    ("monetary", ("monetary policy", "central bank", "interest rate", "money supply", "reserve requirement", "open market operations", "banking system")),
    ("fiscal", ("fiscal policy", "taxation", " tax", "government budget", "government spending", "budget deficit", "public debt", "subsidy")),
    ("trade", ("international trade", "import", "export", "tariff", "exchange rate", "globalization", "globalisation", "balance of payments", "comparative advantage")),
    ("development", ("economic development", "poverty", "inequality", "human development", "hdi", "standard of living", "sustainable development")),
    ("circular_flow", ("circular flow", "households and firms", "economic agents", "flow of income")),
    ("macro", ("gdp", "gross domestic product", "inflation", "unemployment", "recession", "business cycle", "economic growth", "macroeconomics", "aggregate demand")),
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
        experience_id=f"ce-{family}",
        title=title,
        caption=caption,
        alt_text=alt,
        outline_text=outline(lines),
        steps=steps,
        family=family,
        speed_ms=1400,
    )


def _branches(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    spokes = ["Executive", "Legislature", "Judiciary", "Constitution", "Citizens"]
    explanations = [
        "The executive implements and administers policy and public services, within the law.",
        "The legislature makes, amends, and repeals laws, and authorises public spending.",
        "The judiciary interprets the law and decides disputes, including disputes about government action.",
        "A constitution sets the framework of powers and limits; amendment usually follows a special procedure.",
        "Citizens participate through elections, representation, petition, and public debate.",
    ]
    steps = [
        step(
            f"ce-branches-{i}",
            spoke,
            explanation,
            html=hub("State", spokes, active=i, height=380),
            legend="Separation of powers distributes authority; checks and balances let each branch scrutinise the others.",
        )
        for i, (spoke, explanation) in enumerate(zip(spokes, explanations))
    ]
    steps.append(
        step(
            "ce-branches-5",
            "Checks and balances",
            "Each branch has ways to limit the others. The exact mechanisms depend on the constitutional system.",
            html=table(
                ["Check", "Example"],
                [
                    ["Legislature on executive", "Approval of budgets, questions, and votes of confidence."],
                    ["Executive on legislature", "A limited veto or delegated rule-making power."],
                    ["Judiciary on both", "Review of whether action is lawful and consistent with the constitution."],
                    ["Legislature on judiciary", "Appointment confirmation and, in some systems, removal procedures."],
                ],
                highlight=0,
            )
            + callout("System matters", "Presidential, parliamentary, and hybrid systems distribute these powers differently.", tone="info"),
            legend="The purpose is to prevent unchecked power, not to make government impossible.",
        )
    )
    return _exp(
        blueprint,
        family="branches",
        title="Three branches and checks and balances",
        caption=(
            "Government authority is commonly divided into executive, legislative, and judicial functions. "
            "The exact division and the available checks depend on the constitutional system."
        ),
        alt="Hub diagram of executive, legislature, judiciary, constitution, and citizens, plus a checks table.",
        steps=steps,
        lines=(
            "The executive administers policy.",
            "The legislature makes law and authorises spending.",
            "The judiciary interprets law and reviews legality.",
            "Constitutions set powers and limits.",
            "Checks and balances constrain each branch.",
        ),
    )


def _constitution(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "ce-const-0",
            "Rule of law",
            "Rule of law means public power is exercised under known rules, and the same law applies to officials and citizens.",
            html=callout(
                "Core idea",
                "No one is above the law; decisions must have a legal basis and be reviewable.",
                tone="good",
            )
            + chain(
                [
                    {"title": "Known rules", "subtitle": "public and predictable"},
                    {"title": "Equal application", "subtitle": "officials are accountable too"},
                    {"title": "Independent review", "subtitle": "courts or tribunals"},
                    {"title": "Rights protection", "subtitle": "limits on power"},
                ],
                0,
            ),
            legend="Rule of law is about constraints on power, not only law enforcement.",
        ),
        step(
            "ce-const-1",
            "Separation of powers",
            "A constitution distributes authority across institutions and defines how they interact.",
            html=hub("Constitution", ["Executive", "Legislature", "Judiciary", "Citizens"], active=0, height=340),
            legend="Separation is never absolute; the design matters more than the label.",
        ),
        step(
            "ce-const-2",
            "Rights and duties",
            "Rights protect individuals and groups; duties describe obligations that may accompany them. The specific list depends on the constitution and law.",
            html=table(
                ["Rights (examples)", "Duties (examples)"],
                [
                    ["Expression and peaceful assembly", "Respect the rights of others"],
                    ["Fair trial and due process", "Obey lawful orders and pay lawful taxes"],
                    ["Education or basic welfare, where provided", "Serve on a jury or in public office, where required"],
                    ["Equality before the law", "Use public resources honestly"],
                ],
                highlight=0,
            )
            + callout("Not universal", "Do not assume a specific right or duty exists everywhere; check the relevant constitutional text.", tone="warn"),
            legend="Rights and duties are legal and political constructs, not a universal fixed list.",
        ),
        step(
            "ce-const-3",
            "Amendment and interpretation",
            "Constitutions change through amendment and interpretation. Both usually involve deliberate procedures and public reason.",
            html=chain(
                [
                    {"title": "Proposal", "subtitle": "legislature or citizens' initiative"},
                    {"title": "Deliberation", "subtitle": "public and institutional debate"},
                    {"title": "Approval", "subtitle": "special majority or referendum"},
                    {"title": "Interpretation", "subtitle": "courts apply the text to new cases"},
                ],
                2,
                box_h=80,
            ),
            legend="A constitution is not merely a document; it is an ongoing practice of interpretation.",
        ),
    ]
    return _exp(
        blueprint,
        family="constitution",
        title="Constitutional principles and amendment",
        caption=(
            "Constitutions define and limit public power through rule of law, separated institutions, rights, and duties. "
            "Amendment and interpretation are part of constitutional practice."
        ),
        alt="Rule-of-law chain, separation-of-powers hub, rights and duties table, and amendment flow.",
        steps=steps,
        lines=(
            "Rule of law constrains public power.",
            "Separation of powers distributes authority.",
            "Rights and duties depend on the constitutional text.",
            "Amendment follows a deliberate procedure.",
            "Courts interpret the constitution in new cases.",
        ),
    )


def _lawmaking(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Draft", "subtitle": "policy proposal becomes a bill"},
        {"title": "Committee", "subtitle": "inspect, hear evidence, amend"},
        {"title": "Debate", "subtitle": "principles and details"},
        {"title": "Vote", "subtitle": "legislative approval"},
        {"title": "Assent", "subtitle": "formal approval"},
        {"title": "Implement", "subtitle": "regulations and enforcement"},
    ]
    steps = [
        step(
            f"ce-law-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i),
            legend="Procedures differ between countries and chambers; the order may include extra readings or review.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "A bill is drafted from a policy proposal, often with legal and impact analysis.",
                    "A committee scrutinises the bill, hears evidence, and may propose amendments.",
                    "The chamber debates the principle and details of the proposed law.",
                    "A vote decides whether the bill proceeds; rules may require more than one vote.",
                    "Formal assent makes the bill law according to the constitutional procedure.",
                    "Implementation often needs regulations, budgets, guidance, and enforcement.",
                ],
            )
        )
    ]
    return _exp(
        blueprint,
        family="lawmaking",
        title="How a bill becomes law",
        caption=(
            "The lawmaking sequence turns a proposal into an enforceable act through drafting, scrutiny, debate, approval, and implementation. "
            "The exact procedure is system-specific."
        ),
        alt="Six-stage lawmaking process chain.",
        steps=steps,
        lines=(
            "A proposal is drafted as a bill.",
            "Committees scrutinise and amend it.",
            "The chamber debates and votes.",
            "Formal assent makes it law.",
            "Implementation requires regulations and enforcement.",
        ),
    )


def _elections(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Nomination", "subtitle": "candidates and eligibility"},
        {"title": "Campaign", "subtitle": "information and debate"},
        {"title": "Voting", "subtitle": "secret ballot"},
        {"title": "Counting", "subtitle": "transparent tally"},
        {"title": "Result", "subtitle": "seat allocation"},
        {"title": "Transfer", "subtitle": "peaceful transition"},
    ]
    steps = [
        step(
            f"ce-elect-{i}",
            item["title"],
            explanation,
            html=timeline([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=VIOLET),
            legend="Electoral systems differ: first-past-the-post, proportional, and mixed systems allocate seats differently.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Nomination rules determine who can stand and how candidates appear on the ballot.",
                    "A campaign should give voters information and room for debate, within campaign-finance and conduct rules.",
                    "Voting is typically secret to protect free choice.",
                    "Transparent counting and observers support confidence in the result.",
                    "Seats are allocated according to the electoral system, not simply the national vote share.",
                    "A peaceful transfer of power is a defining test of constitutional government.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "ce-elect-6",
            "Election quality checklist",
            "A formal election is not automatically a meaningful one.",
            html=table(
                ["Question", "Why it matters"],
                [
                    ["Can all eligible citizens vote?", "Suffrage and access shape the result."],
                    ["Is the ballot secret and secure?", "Protects voters from pressure."],
                    ["Can observers scrutinise counting?", "Makes fraud harder and disputes checkable."],
                    ["Are campaign rules enforced?", "Unequal resources can distort competition."],
                    ["Will losers accept the result?", "Peaceful transfer depends on legitimacy."],
                ],
                highlight=0,
            ),
            legend="Assess elections on process and rights, not only turnout.",
        )
    )
    return _exp(
        blueprint,
        family="elections",
        title="Election process and quality",
        caption=(
            "An election runs from nomination through campaign and voting to counting and transfer of power. "
            "Its quality depends on access, secrecy, scrutiny, and acceptance of results."
        ),
        alt="Election timeline and a table of election-quality questions.",
        steps=steps,
        lines=(
            "Nomination rules shape the ballot.",
            "Campaigns should inform voters.",
            "Voting is secret; counting is observable.",
            "Seat allocation depends on the electoral system.",
            "Peaceful transfer is a test of legitimacy.",
        ),
    )


def _supply_demand(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    quantity = ["Q1", "Q2", "Q3", "Q4", "Q5"]
    demand = [90, 75, 60, 45, 30]
    supply = [30, 45, 60, 75, 90]
    steps = [
        step(
            "ce-sd-0",
            "Demand slopes downward",
            "At lower prices, buyers generally want more. The demand curve shows this inverse relationship, holding other things equal.",
            html=line_chart(
                quantity,
                [{"name": "Demand", "values": demand, "color": SKY}],
                active=2,
            ),
            legend="Horizontal axis: quantity. Vertical axis: price (illustrative values).",
        ),
        step(
            "ce-sd-1",
            "Supply slopes upward",
            "At higher prices, producers generally offer more because the activity becomes more attractive.",
            html=line_chart(
                quantity,
                [{"name": "Supply", "values": supply, "color": AMBER}],
                active=2,
            ),
            legend="The curves are illustrative; real slope and position depend on the market.",
        ),
        step(
            "ce-sd-2",
            "Equilibrium",
            "Where the curves cross, quantity demanded equals quantity supplied at that price. A shortage or surplus pushes price toward this point, if the market adjusts freely.",
            html=line_chart(
                quantity,
                [
                    {"name": "Demand", "values": demand, "color": SKY},
                    {"name": "Supply", "values": supply, "color": AMBER},
                ],
                active=2,
            )
            + callout("Ceteris paribus", "A curve shift comes from a change in a condition other than price, such as income, costs, or technology.", tone="info"),
            legend="Equilibrium is a model result, not a guaranteed real-world outcome.",
        ),
        step(
            "ce-sd-3",
            "Shifts versus movements",
            "A price change moves along a curve. A change in another determinant shifts the whole curve.",
            html=table(
                ["Change", "Effect"],
                [
                    ["Buyers' income rises (normal good)", "Demand shifts right."],
                    ["Production cost falls", "Supply shifts right."],
                    ["A price ceiling is set below equilibrium", "Persistent shortage is likely."],
                    ["A price floor is set above equilibrium", "Persistent surplus is likely."],
                ],
                highlight=0,
            ),
            legend="Keep the distinction clear: movement along a curve is not the same as a shift.",
        ),
    ]
    return _exp(
        blueprint,
        family="supply_demand",
        title="Supply, demand, and equilibrium",
        caption=(
            "The supply-and-demand model shows how price and quantity relate under stated assumptions. "
            "The chart values are illustrative; the reasoning matters more than the exact numbers."
        ),
        alt="Demand curve, supply curve, and equilibrium shown on illustrative line charts.",
        steps=steps,
        lines=(
            "Demand generally falls as price rises.",
            "Supply generally rises as price rises.",
            "Equilibrium is where quantity demanded equals quantity supplied.",
            "Price changes move along a curve; other changes shift it.",
        ),
    )


def _market_structures(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "ce-market-0",
            "Compare market structures",
            "Market structure describes the number of firms, product similarity, entry conditions, and price power.",
            html=table(
                ["Structure", "Firms", "Price power", "Entry"],
                [
                    ["Perfect competition", "Many", "None", "Easy"],
                    ["Monopolistic competition", "Many", "Some", "Easy"],
                    ["Oligopoly", "Few", "Considerable", "Difficult"],
                    ["Monopoly", "One", "Substantial", "Blocked"],
                ],
                highlight=0,
                dense=True,
            ),
            legend="Real markets are often between categories; the model is a comparison tool.",
        ),
        step(
            "ce-market-1",
            "Perfect competition is a benchmark",
            "The benchmark assumes many small firms, identical products, full information, and free entry.",
            html=callout(
                "Why use an unrealistic model?",
                "It isolates how competition constrains price and profit. Real markets are judged against it, not assumed to match it.",
                tone="info",
            )
            + table(
                ["Assumption", "If it fails"],
                [
                    ["Identical products", "Firms may compete on brand and quality."],
                    ["Free entry", "Incumbents may keep above-normal profit."],
                    ["Full information", "Sellers may exploit information gaps."],
                ],
            ),
            legend="A benchmark is useful precisely because it is a limiting case.",
        ),
        step(
            "ce-market-2",
            "Monopoly and oligopoly",
            "A monopoly has one seller; an oligopoly has a few interdependent sellers. Interdependence makes strategic behaviour important.",
            html=table(
                ["Issue", "Monopoly", "Oligopoly"],
                [
                    ["Price power", "High", "Considerable but constrained by rivals"],
                    ["Entry", "Blocked", "Difficult"],
                    ["Key risk", "Consumer harm and inefficiency", "Collusion or coordinated conduct"],
                    ["Policy focus", "Regulation and competition law", "Merger review and anti-collusion"],
                ],
                highlight=0,
            )
            + callout("Competition policy", "Market definition and evidence of market power matter more than the label alone.", tone="warn"),
            legend="Regulators assess conduct and effects, not just the number of firms.",
        ),
    ]
    return _exp(
        blueprint,
        family="market_structures",
        title="Market structures compared",
        caption=(
            "Market structures differ in the number of firms, price power, and entry conditions. "
            "Perfect competition is a benchmark; monopoly and oligopoly highlight market power and policy concerns."
        ),
        alt="Comparison table of market structures and tables explaining competition and policy.",
        steps=steps,
        lines=(
            "Structure combines firm count, product type, entry, and price power.",
            "Perfect competition is a limiting benchmark.",
            "Oligopoly involves strategic interdependence.",
            "Competition policy examines market power and conduct.",
        ),
    )


def _macro(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    periods = ["Y1", "Y2", "Y3", "Y4", "Y5", "Y6", "Y7", "Y8"]
    output = [100, 104, 108, 103, 98, 102, 109, 114]
    steps = [
        step(
            "ce-macro-0",
            "Expansion",
            "During an expansion, output and employment tend to rise. The chart is illustrative, not a forecast.",
            html=line_chart(periods, [{"name": "Real output", "values": output, "color": TEAL}], active=1),
            legend="The vertical axis is an index, not a currency amount.",
        ),
        step(
            "ce-macro-1",
            "Peak",
            "A peak is a turning point: growth may slow or reverse. It is identified with hindsight, not by a single data point.",
            html=line_chart(periods, [{"name": "Real output", "values": output, "color": TEAL}], active=2),
            legend="Turning points are easier to label after the data are revised.",
        ),
        step(
            "ce-macro-2",
            "Contraction",
            "A contraction is a fall in activity. A deep or prolonged contraction is often called a recession, depending on the definition used.",
            html=line_chart(periods, [{"name": "Real output", "values": output, "color": TEAL}], active=3),
            legend="Definitions of recession differ; some use two quarters of falling output, others a broader judgement.",
        ),
        step(
            "ce-macro-3",
            "Trough",
            "The trough is the low point before recovery. Unemployment often lags the recovery in output.",
            html=line_chart(periods, [{"name": "Real output", "values": output, "color": TEAL}], active=4),
            legend="Labour-market effects can persist after output starts to recover.",
        ),
        step(
            "ce-macro-4",
            "Recovery",
            "Recovery is a sustained rise from the trough. The path need not return to the old trend.",
            html=line_chart(periods, [{"name": "Real output", "values": output, "color": TEAL}], active=6)
            + table(
                ["Indicator", "Typical movement in expansion"],
                [
                    ["Real GDP", "Rises"],
                    ["Unemployment", "Falls, often with a lag"],
                    ["Inflation", "May rise if demand outpaces capacity"],
                ],
            ),
            legend="Indicators do not move together mechanically; supply shocks can change the pattern.",
        ),
    ]
    return _exp(
        blueprint,
        family="macro",
        title="Business cycle and macroeconomic indicators",
        caption=(
            "The business cycle describes recurring expansion and contraction in activity. "
            "The output path is illustrative; turning points and indicator relationships are model-based, not forecasts."
        ),
        alt="Illustrative business-cycle line chart and a table of indicator movements.",
        steps=steps,
        lines=(
            "Expansions raise output and usually employment.",
            "Peaks and troughs are turning points.",
            "Recession definitions vary.",
            "Unemployment can lag output.",
            "Recovery need not restore the previous trend.",
        ),
    )


def _fiscal(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    categories = ["Education", "Health", "Defence", "Infrastructure", "Debt interest", "Other"]
    values = [22, 18, 14, 12, 9, 25]
    steps = [
        step(
            "ce-fiscal-0",
            "Where public money goes",
            "A budget allocates spending across priorities. The values here are illustrative percentages, not a real country's budget.",
            html=bar_chart(categories, values, active=0, unit="%", accent=AMBER),
            legend="Bar charts compare categories; they do not show whether the allocation is wise.",
        ),
        step(
            "ce-fiscal-1",
            "Fiscal policy has two main levers",
            "Governments can change spending, taxation, or both. The appropriate mix depends on objectives and constraints.",
            html=chain(
                [
                    {"title": "Spending", "subtitle": "public services and investment"},
                    {"title": "Taxation", "subtitle": "revenue and incentives"},
                    {"title": "Aggregate demand", "subtitle": "total planned spending"},
                    {"title": "Output and jobs", "subtitle": "short-run effect"},
                    {"title": "Prices and debt", "subtitle": "constraints and trade-offs"},
                ],
                0,
                box_h=78,
            ),
            legend="Expansionary policy aims to raise demand; contractionary policy aims to reduce it.",
        ),
        step(
            "ce-fiscal-2",
            "Deficits and debt are different",
            "A deficit is a flow in one period; debt is a stock accumulated over time. Interest costs depend on the debt level and rates.",
            html=table(
                ["Term", "Meaning"],
                [
                    ["Budget deficit", "Spending exceeds revenue in a period."],
                    ["Public debt", "Accumulated borrowing outstanding."],
                    ["Automatic stabiliser", "Spending or tax that changes with the cycle without a new decision."],
                    ["Crowding out", "Higher government borrowing may raise private borrowing costs."],
                ],
                highlight=0,
            )
            + callout("Trade-offs", "Timing, size, and composition matter; fiscal policy is not a free lunch.", tone="warn"),
            legend="The debt ratio depends on growth, inflation, interest rates, and the primary balance.",
        ),
    ]
    return _exp(
        blueprint,
        family="fiscal",
        title="Government budget and fiscal policy",
        caption=(
            "Fiscal policy uses spending and taxation to influence demand and public objectives. "
            "The budget chart is illustrative; deficits and debt are related but not identical."
        ),
        alt="Illustrative budget bar chart and fiscal-policy transmission chain.",
        steps=steps,
        lines=(
            "Budgets allocate spending across priorities.",
            "Spending and taxation are the two main levers.",
            "A deficit is a flow; debt is a stock.",
            "Timing and constraints shape the outcome.",
        ),
    )


def _monetary(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Policy rate", "subtitle": "central bank sets its rate"},
        {"title": "Bank rates", "subtitle": "borrowing and saving costs"},
        {"title": "Demand", "subtitle": "spending and investment"},
        {"title": "Prices and jobs", "subtitle": "inflation and activity"},
        {"title": "Review", "subtitle": "data and lags"},
    ]
    steps = [
        step(
            f"ce-money-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=TEAL),
            legend="Transmission is indirect and works with lags; the simple chain omits many channels.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "A central bank changes its policy rate or uses other tools to influence short-term interest rates.",
                    "Policy rates influence commercial borrowing, mortgage, and saving rates, though not one-for-one.",
                    "Higher borrowing costs tend to reduce spending and investment; lower rates tend to encourage them.",
                    "Demand pressure can affect inflation and employment, alongside supply shocks and expectations.",
                    "Policy is reviewed against incoming data. Effects appear with a lag, so overreacting to one release is risky.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "ce-money-5",
            "Tools and limits",
            "Monetary policy is one instrument with several tools and real limits.",
            html=table(
                ["Tool", "Main idea"],
                [
                    ["Policy interest rate", "Price of short-term money."],
                    ["Reserve requirements", "Amount banks must hold; used less actively in many systems."],
                    ["Open market operations", "Buying or selling assets to influence liquidity."],
                    ["Forward guidance", "Communicating the likely policy path."],
                ],
                highlight=0,
            )
            + callout("Not omnipotent", "Monetary policy cannot by itself fix a supply shock or create real productive capacity.", tone="warn"),
            legend="Central-bank independence and credibility affect how expectations respond.",
        )
    )
    return _exp(
        blueprint,
        family="monetary",
        title="Monetary policy transmission",
        caption=(
            "Monetary policy moves from the policy rate through bank rates to demand, prices, and jobs. "
            "The chain is a simplification; lags, expectations, and supply shocks matter."
        ),
        alt="Monetary-policy transmission chain and a table of policy tools.",
        steps=steps,
        lines=(
            "The central bank changes its policy rate or tools.",
            "Bank borrowing and saving rates respond.",
            "Demand responds with a lag.",
            "Prices and employment are affected.",
            "Policy is reviewed against data.",
        ),
    )


def _trade(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "ce-trade-0",
            "Why countries trade",
            "Trade allows specialisation. Comparative advantage explains gains even when one country is more productive in everything.",
            html=chain(
                [
                    {"title": "Specialise", "subtitle": "lower opportunity cost"},
                    {"title": "Trade", "subtitle": "exchange goods and services"},
                    {"title": "Consume", "subtitle": "beyond domestic production"},
                    {"title": "Adjust", "subtitle": "winners and losers"},
                ],
                0,
                box_h=80,
            ),
            legend="Comparative advantage is about opportunity cost, not absolute productivity.",
        ),
        step(
            "ce-trade-1",
            "Tariffs and prices",
            "A tariff is a tax on imports. It raises the domestic price and protects producers, while consumers usually pay more.",
            html=table(
                ["Effect", "Direction"],
                [
                    ["Import price", "Rises"],
                    ["Domestic producer surplus", "Often rises"],
                    ["Consumer surplus", "Often falls"],
                    ["Government revenue", "Rises from the tariff"],
                    ["Overall welfare", "Usually falls, but distributional effects differ"],
                ],
                highlight=0,
            )
            + callout("Distribution matters", "Aggregate gains or losses hide who wins and who loses.", tone="info"),
            legend="The size of each effect depends on elasticities and market structure.",
        ),
        step(
            "ce-trade-2",
            "Exchange rates and the balance of payments",
            "The exchange rate changes the relative price of imports and exports. The balance of payments records transactions with the rest of the world.",
            html=table(
                ["Concept", "Working idea"],
                [
                    ["Appreciation", "Currency buys more foreign currency; imports cheaper, exports dearer."],
                    ["Depreciation", "Currency buys less; imports dearer, exports cheaper."],
                    ["Current account", "Trade in goods and services, plus income flows."],
                    ["Financial account", "Cross-border investment and asset flows."],
                ],
                highlight=0,
            ),
            legend="Exchange-rate movements affect different groups differently.",
        ),
    ]
    return _exp(
        blueprint,
        family="trade",
        title="Trade, tariffs, and exchange rates",
        caption=(
            "Trade enables specialisation and exchange, but gains are unevenly distributed. "
            "Tariffs and exchange-rate changes alter prices and the balance of payments."
        ),
        alt="Trade specialisation chain and tables on tariffs, exchange rates, and the balance of payments.",
        steps=steps,
        lines=(
            "Comparative advantage is about opportunity cost.",
            "Tariffs raise import prices.",
            "Consumers and producers are affected differently.",
            "Exchange rates change relative prices.",
            "The balance of payments records external flows.",
        ),
    )


def _circular_flow(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    spokes = ["Households", "Firms", "Government", "Banks", "Foreign sector"]
    explanations = [
        "Households supply labour and other factors, receive income, and spend on goods and services.",
        "Firms hire factors, produce output, pay wages and profits, and sell to buyers.",
        "Government collects taxes, spends on public services, and transfers income.",
        "Banks channel savings into lending and create deposit money through lending.",
        "The foreign sector buys exports, supplies imports, and participates in financial flows.",
    ]
    steps = [
        step(
            f"ce-flow-{i}",
            spoke,
            explanation,
            html=hub("Economy", spokes, active=i, height=380),
            legend="Arrows in a full circular-flow diagram represent both money and real resources.",
        )
        for i, (spoke, explanation) in enumerate(zip(spokes, explanations))
    ]
    return _exp(
        blueprint,
        family="circular_flow",
        title="Circular flow of income",
        caption=(
            "The circular-flow model shows households, firms, government, banks, and the foreign sector linked by money and resource flows. "
            "It is a simplification of a complex economy."
        ),
        alt="Hub diagram of economic agents in a circular-flow model.",
        steps=steps,
        lines=(
            "Households supply factors and demand goods.",
            "Firms produce and pay incomes.",
            "Government taxes, spends, and transfers.",
            "Banks intermediate saving and lending.",
            "The foreign sector links trade and finance.",
        ),
    )


def _development(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    labels = ["Income", "Health", "Education", "Equality", "Environment"]
    values = [62, 71, 68, 54, 59]
    steps = [
        step(
            "ce-dev-0",
            "Development is multidimensional",
            "Income alone does not capture well-being. Health, education, inequality, and environmental quality are also part of development.",
            html=bar_chart(labels, values, active=0, unit="", accent=SKY),
            legend="Illustrative index values (0-100) for teaching; they are not measurements of any country.",
        ),
        step(
            "ce-dev-1",
            "Human development",
            "The Human Development Index combines income, health, and education. It is a summary, not a complete account of well-being.",
            html=table(
                ["Dimension", "Example indicator"],
                [
                    ["Health", "Life expectancy at birth"],
                    ["Education", "Expected and mean years of schooling"],
                    ["Income", "Gross national income per capita"],
                    ["Not included", "Inequality, safety, political freedom, environment"],
                ],
                highlight=0,
            )
            + callout("Composite index", "A single number hides trade-offs and measurement choices.", tone="info"),
            legend="Always inspect the components and the year of measurement.",
        ),
        step(
            "ce-dev-2",
            "Inequality and sustainability",
            "Average progress can coexist with deep inequality. Sustainable development adds intergenerational and environmental constraints.",
            html=table(
                ["Question", "Why it matters"],
                [
                    ["Who benefited from growth?", "Averages can hide exclusion."],
                    ["Is the gain durable?", "Resource depletion can look like income today."],
                    ["Are basic capabilities protected?", "Health and education enable further progress."],
                    ["Who bears environmental costs?", "Pollution is often unevenly distributed."],
                ],
                highlight=0,
            ),
            legend="Development policy involves value judgements about priorities and distribution.",
        ),
    ]
    return _exp(
        blueprint,
        family="development",
        title="Development beyond GDP",
        caption=(
            "Development includes income, health, education, inequality, and environmental quality. "
            "The chart is illustrative and the HDI is a summary with known limitations."
        ),
        alt="Illustrative development-indicator bar chart and tables on HDI and inequality.",
        steps=steps,
        lines=(
            "Development is multidimensional.",
            "HDI combines health, education, and income.",
            "Averages can hide inequality.",
            "Sustainability adds environmental and intergenerational concerns.",
        ),
    )


_BUILDERS = {
    "branches": _branches,
    "constitution": _constitution,
    "lawmaking": _lawmaking,
    "elections": _elections,
    "supply_demand": _supply_demand,
    "market_structures": _market_structures,
    "macro": _macro,
    "fiscal": _fiscal,
    "monetary": _monetary,
    "trade": _trade,
    "circular_flow": _circular_flow,
    "development": _development,
}


class CivicsEconomyEngine:
    """Basic educational visuals for civics and economics topics."""

    subject = "Civics and Economy"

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
                        "This engine covers basic civics and economics: government structure, constitutions, lawmaking, "
                        "elections, supply and demand, market structures, macro indicators, fiscal and monetary policy, trade, "
                        "circular flow, and development."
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


__all__ = ["CivicsEconomyEngine"]
