"""Computer Assembly visual engine (Phase 6).

Basic educational visuals: component maps, assembly order, safety checks,
compatibility matrices, boot flow, cooling airflow, power budgets, storage
comparisons, and troubleshooting flow. No hardware is accessed or benchmarked.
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
    bar_chart,
    callout,
    chain,
    hub,
    pills,
    table,
    timeline,
)
from studymate.visualization.models import VisualExperienceSpec, VisualStep

_UNSUPPORTED: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Board-Level Soldering / Micro-Repair", ("soldering", "micro-soldering", "board-level repair", "reflow", "bga reball", "component-level repair")),
    ("Overclocking and Benchmarking", ("overclock", "benchmark score", "performance benchmark", "gpu benchmark", "cpu benchmark")),
    ("Thermal Simulation", ("thermal simulation", "cfd simulation", "heat transfer model")),
    ("Data Recovery", ("data recovery", "recover deleted files", "failed drive recovery")),
)

_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("safety", ("safety", "esd", "electrostatic", "static electricity", "antistatic", "anti-static", "grounding", "wrist strap", "precaution")),
    ("troubleshooting", ("troubleshoot", "no display", "no boot", "won't boot", "wont boot", "beep code", "diagnose", "fault", "not working", "won't start", "debug")),
    ("compatibility", ("compatibility", "compatible", "socket", "chipset", "ddr4", "ddr5", "form factor", "bottleneck", "match components", "will it fit")),
    ("storage", ("storage", "ssd", "hdd", "nvme", "sata", "raid", "hard drive")),
    ("power", ("power supply", "psu", "wattage", "voltage", "24-pin", "8-pin", "power budget", "connector")),
    ("cooling", ("cooling", "thermal", "fan", "heatsink", "airflow", "temperature", "thermal paste", "radiator")),
    ("boot", ("bios", "uefi", "boot", "post", "firmware", "boot order", "operating system installation", "startup")),
    ("upgrade", ("upgrade", "replace", "install new", "add ram", "add storage", "swap component")),
    ("assembly", ("assemble", "assembly", "build a pc", "build pc", "step by step", "installation procedure", "install components", "first build")),
    ("peripherals", ("peripheral", "pci", "expansion card", "usb", "ports", "monitor", "keyboard", "mouse")),
    ("components", ("component", "cpu", "processor", "ram", "memory", "motherboard", "gpu", "graphics card", "case", "cooler", "hardware", "parts")),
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
        experience_id=f"ca-{family}",
        title=title,
        caption=caption,
        alt_text=alt,
        outline_text=outline(lines),
        steps=steps,
        family=family,
        speed_ms=1400,
    )


def _components(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    parts = [
        ("CPU", "Executes instructions; fits a specific socket."),
        ("Motherboard", "Connects components and routes power and data."),
        ("RAM", "Temporary working memory; must match the board's supported type."),
        ("Storage", "Persistent data on SSD or HDD."),
        ("GPU", "Renders graphics and accelerates parallel workloads."),
        ("PSU", "Converts mains power and supplies stable rails."),
        ("Cooler", "Moves heat away from the CPU or GPU."),
        ("Case", "Houses and protects parts and shapes airflow."),
    ]
    steps = [
        step(
            f"ca-comp-{i}",
            name,
            explanation,
            html=hub("PC", [name for name, _ in parts], active=i, height=420),
            legend="Each component has a role and a compatibility surface (socket, slot, connector, or form factor).",
        )
        for i, (name, explanation) in enumerate(parts)
    ]
    steps.append(
        step(
            "ca-comp-8",
            "Components form a system",
            "A working build is a set of compatible parts, not a list of individually good parts.",
            html=table(
                ["Component", "Main function", "Key compatibility"],
                [
                    ["CPU", "Execute instructions", "Socket and chipset"],
                    ["RAM", "Working memory", "DDR generation, slots, speed"],
                    ["Motherboard", "Connect and power", "CPU socket, form factor, ports"],
                    ["PSU", "Supply power", "Wattage, connectors, efficiency"],
                    ["GPU", "Graphics and parallel compute", "Slot, case length, PSU cables"],
                ],
                highlight=2,
                dense=True,
            ),
            legend="Check the motherboard manual first; it is the compatibility hub.",
        )
    )
    return _exp(
        blueprint,
        family="components",
        title="PC components and their roles",
        caption=(
            "A PC is a system of components. The map shows each part's role; the final table shows the "
            "compatibility surface that connects it to the rest of the build."
        ),
        alt="Hub diagram of eight PC components and a table of roles and compatibility.",
        steps=steps,
        lines=(
            "The CPU executes instructions.",
            "The motherboard connects and powers components.",
            "RAM is temporary working memory.",
            "Storage keeps data persistently.",
            "The PSU supplies power within specification.",
            "Cooling removes heat.",
        ),
    )


def _safety(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "ca-safety-0",
            "Protect people first",
            "Disconnect mains power before working inside the case. Never open a PSU; stored charge can be lethal.",
            html=callout(
                "Non-negotiable",
                "Unplug the power cable and wait before touching internal components. Do not attempt to repair a PSU.",
                tone="bad",
            )
            + chain(
                [
                    {"title": "Unplug", "subtitle": "remove mains power"},
                    {"title": "Wait", "subtitle": "let charge dissipate"},
                    {"title": "Ground yourself", "subtitle": "touch bare metal or use a strap"},
                    {"title": "Work dry", "subtitle": "no liquids, no damaged cables"},
                ],
                0,
                box_h=72,
            ),
            legend="Safety procedures are not optional steps to skip for speed.",
        ),
        step(
            "ca-safety-1",
            "Protect components from ESD",
            "Electrostatic discharge can damage parts without an obvious sign. Handle boards by the edges and use an anti-static surface.",
            html=table(
                ["Precaution", "Reason"],
                [
                    ["Use an anti-static wrist strap", "Equalises charge with the chassis."],
                    ["Touch bare unpainted metal", "A common grounding step when no strap is available."],
                    ["Handle cards by the edges", "Avoids touching contacts and sensitive components."],
                    ["Keep parts in anti-static bags", "Reduces charge buildup during storage."],
                    ["Avoid carpet and dry air", "Both increase static risk."],
                ],
                highlight=0,
            )
            + callout("No magic", "A strap reduces risk; it does not make careless handling safe.", tone="warn"),
            legend="ESD damage may not stop the part immediately; it can cause intermittent faults later.",
        ),
        step(
            "ca-safety-2",
            "Work safely and neatly",
            "A clean, well-lit workspace reduces both electrical and physical risk.",
            html=table(
                ["Check", "Why"],
                [
                    ["Stable surface, good light", "Prevents drops and misconnected cables."],
                    ["No food or drink", "Liquid damage is severe and not covered by warranty."],
                    ["Correct tools", "Avoids damaged screws, sockets, and scratched boards."],
                    ["Keep magnetic/static sources away", "Protects data and sensitive parts."],
                ],
                highlight=0,
            ),
            legend="If you are unsure about a connector, stop and check the manual before forcing it.",
        ),
    ]
    return _exp(
        blueprint,
        family="safety",
        title="PC assembly safety and ESD",
        caption=(
            "Safety comes before speed: disconnect power, avoid opening the PSU, ground yourself, and handle parts by their edges. "
            "ESD damage can be invisible and intermittent."
        ),
        alt="Safety chain, ESD precautions table, and workspace checklist.",
        steps=steps,
        lines=(
            "Disconnect mains power before working.",
            "Do not open the power supply.",
            "Ground yourself and handle boards by the edges.",
            "Use an anti-static surface and bags.",
            "Work dry and with the right tools.",
        ),
    )


def _assembly(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Prepare", "subtitle": "workspace and parts"},
        {"title": "CPU and RAM", "subtitle": "often fitted before the board goes in"},
        {"title": "Cooler", "subtitle": "mount and connect"},
        {"title": "Motherboard", "subtitle": "standoffs and I/O shield"},
        {"title": "PSU and drives", "subtitle": "mount and route"},
        {"title": "GPU and cables", "subtitle": "seat fully, connect power"},
        {"title": "First boot", "subtitle": "POST, firmware, then OS"},
    ]
    steps = [
        step(
            f"ca-build-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, box_h=62, gap=16),
            legend="Order can vary with the case and cooler, but compatibility and access should drive it.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Clear a stable, dry workspace. Check the motherboard manual and confirm all parts are present and compatible.",
                    "Fit the CPU in the correct orientation, then seat RAM fully. Some coolers are easier to mount before the board is in the case.",
                    "Apply the correct amount of thermal paste if required, mount the cooler evenly, and connect its fan header.",
                    "Install standoffs for the board's form factor, fit the I/O shield, and screw the board down without over-tightening.",
                    "Mount the PSU with its fan unobstructed, install drives, and route power cables before the space gets crowded.",
                    "Seat the GPU in the correct slot until the latch clicks, then connect the required PCIe power cables.",
                    "Power on and observe POST. Enter firmware setup, check that drives and memory are detected, then install the OS.",
                ],
            )
        )
    ]
    return _exp(
        blueprint,
        family="assembly",
        title="PC assembly order",
        caption=(
            "A safe build order groups work by access and compatibility: prepare, fit CPU and RAM, mount cooling, "
            "install the board, then power, expansion, cabling, and first boot."
        ),
        alt="Seven-stage PC assembly process chain.",
        steps=steps,
        lines=(
            "Prepare a dry, stable workspace.",
            "Fit CPU and RAM before final mounting where practical.",
            "Mount the cooler evenly.",
            "Install standoffs and the motherboard.",
            "Mount PSU and drives, then route cables.",
            "Seat the GPU and connect power.",
            "Boot, check POST, then install the OS.",
        ),
    )


def _compatibility(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "ca-compat-0",
            "Compatibility is a chain of constraints",
            "Changing one part can invalidate another choice. The motherboard manual is the central reference.",
            html=table(
                ["Constraint", "What to check"],
                [
                    ["CPU socket", "Board socket and chipset support the chosen CPU."],
                    ["Memory", "DDR generation, slot count, and supported speed."],
                    ["Case", "Motherboard form factor and GPU/cooler clearance."],
                    ["PSU", "Wattage headroom and required connectors."],
                    ["Storage", "M.2 or SATA interface available on the board."],
                    ["Cooling", "Socket mounting kit and case airflow."],
                ],
                highlight=0,
                dense=True,
            ),
            legend="A part can be compatible on paper but still blocked by clearance or firmware support.",
        ),
        step(
            "ca-compat-1",
            "Wattage is a budget, not a badge",
            "Estimate sustained load and leave headroom for peaks and future upgrades. Efficiency ratings describe conversion, not maximum output.",
            html=bar_chart(
                ["CPU", "GPU", "Board", "RAM", "Drives", "Fans"],
                [95, 220, 45, 12, 10, 10],
                active=1,
                unit="W",
                accent=AMBER,
            )
            + callout("Illustrative estimate", "Typical planning figures, not a measurement of any specific system. Use the manufacturer's guidance.", tone="info"),
            legend="Total load here is about 392 W; a 550-650 W unit gives headroom, but connector quality also matters.",
        ),
        step(
            "ca-compat-2",
            "Avoid the bottleneck trap",
            "The slowest relevant component limits the task. Match the CPU and GPU to the workload instead of buying the fastest part in isolation.",
            html=table(
                ["Workload", "Usually most important"],
                [
                    ["Gaming at high resolution", "GPU, then CPU"],
                    ["Compiling or simulation", "CPU cores and memory capacity"],
                    ["Large datasets", "RAM capacity and storage speed"],
                    ["General office work", "Responsiveness and reliability over peak speed"],
                ],
                highlight=0,
            ),
            legend="A bottleneck depends on the task; there is no universal ranking.",
        ),
    ]
    return _exp(
        blueprint,
        family="compatibility",
        title="Component compatibility and power budget",
        caption=(
            "Compatibility links CPU, board, memory, case, cooling, storage, and PSU. "
            "The wattage chart is an illustrative planning example, not a measured benchmark."
        ),
        alt="Compatibility constraints table, illustrative wattage bar chart, and workload table.",
        steps=steps,
        lines=(
            "Check the motherboard manual first.",
            "Match CPU socket, memory type, case clearance, storage interface, and cooling mounts.",
            "Leave PSU wattage headroom and check connectors.",
            "A bottleneck depends on the workload.",
        ),
    )


def _boot(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Power", "subtitle": "PSU stabilises rails"},
        {"title": "POST", "subtitle": "basic hardware check"},
        {"title": "Firmware", "subtitle": "BIOS or UEFI initialises"},
        {"title": "Boot device", "subtitle": "select the OS loader"},
        {"title": "Kernel", "subtitle": "OS takes control"},
        {"title": "Login", "subtitle": "user session starts"},
    ]
    steps = [
        step(
            f"ca-boot-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, box_h=70),
            legend="The exact order and messages vary by firmware and operating system.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "The PSU converts mains power and waits for the motherboard's power-good signal.",
                    "POST checks basic hardware. A failure may show a code, beep pattern, or debug LED.",
                    "BIOS or UEFI initialises hardware and applies settings such as boot order and memory profile.",
                    "Firmware selects a boot device and loads the operating system's boot loader.",
                    "The kernel initialises drivers and starts system services.",
                    "A login screen appears when the user session is ready.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "ca-boot-5",
            "Firmware settings that matter",
            "Change firmware settings deliberately and record what changed.",
            html=table(
                ["Setting", "Effect"],
                [
                    ["Boot order", "Which device the firmware tries first."],
                    ["Secure Boot", "May block unsigned boot loaders; check OS support."],
                    ["XMP/EXPO memory profile", "Applies rated memory speed if supported."],
                    ["Virtualisation", "Enables features used by some development tools."],
                    ["Boot mode", "UEFI vs legacy; affects how drives are detected."],
                ],
                highlight=0,
            )
            + callout("Do not guess", "If a setting's effect is unclear, use the board manual or leave it at the default.", tone="warn"),
            legend="A firmware change can make a working system unbootable; note the original value first.",
        )
    )
    return _exp(
        blueprint,
        family="boot",
        title="Boot process and firmware",
        caption=(
            "Booting moves from power and POST through firmware and boot device to the OS kernel and login. "
            "Firmware settings such as boot order and Secure Boot change how that sequence behaves."
        ),
        alt="Six-stage boot process chain and a table of firmware settings.",
        steps=steps,
        lines=(
            "The PSU supplies stable power.",
            "POST checks basic hardware.",
            "Firmware initialises and selects a boot device.",
            "The OS loader and kernel take over.",
            "Login starts the user session.",
        ),
    )


def _cooling(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "ca-cool-0",
            "Follow the airflow path",
            "Cooling works best when intake and exhaust are planned. A common pattern is front and bottom intake with rear and top exhaust.",
            html=chain(
                [
                    {"title": "Intake", "subtitle": "cool air enters"},
                    {"title": "CPU cooler", "subtitle": "heat is transferred to air"},
                    {"title": "GPU and drives", "subtitle": "air picks up more heat"},
                    {"title": "Exhaust", "subtitle": "warm air leaves"},
                ],
                1,
                box_h=84,
            ),
            legend="Arrows are conceptual. Positive pressure (more intake) reduces dust ingress; negative pressure can cool differently.",
        ),
        step(
            "ca-cool-1",
            "Heat transfer and thermal paste",
            "The cooler does not touch the CPU die directly. Thermal paste fills microscopic gaps, then the heatsink spreads heat into the air.",
            html=table(
                ["Layer", "Role"],
                [
                    ["CPU heat spreader", "Spreads heat from the die."],
                    ["Thermal paste", "Fills surface gaps; too much can be messy but is usually less harmful than too little."],
                    ["Cold plate and heatpipes", "Move heat into the heatsink."],
                    ["Fan or radiator", "Moves heat into the air or coolant."],
                ],
                highlight=1,
            )
            + callout("Mounting pressure", "Even mounting matters more than paste brand; follow the cooler's instructions.", tone="info"),
            legend="Temperature depends on load, ambient air, case airflow, and cooler capacity.",
        ),
        step(
            "ca-cool-2",
            "Plan cooling with the case",
            "Clearance, fan mounts, and radiator size must be checked before buying.",
            html=pills([("CPU TDP", AMBER), ("Case clearance", SKY), ("Fan curves", TEAL), ("Airflow path", LIME)])
            + table(
                ["Check", "Question"],
                [
                    ["Cooler height", "Does the case side panel close?"],
                    ["Radiator size", "Are the mounting points and clearances available?"],
                    ["RAM height", "Does the cooler overhang the memory slots?"],
                    ["Fan headers", "Are there enough headers or a hub?"],
                ],
                highlight=0,
            ),
            legend="A larger cooler is not automatically better if it blocks airflow or does not fit.",
        ),
    ]
    return _exp(
        blueprint,
        family="cooling",
        title="Airflow, heat transfer, and clearance",
        caption=(
            "Cooling moves heat from components to the air. Airflow direction, thermal paste, mounting pressure, and physical clearance "
            "all affect whether a cooler works in a specific build."
        ),
        alt="Airflow chain, heat-transfer table, and clearance checklist.",
        steps=steps,
        lines=(
            "Plan intake and exhaust.",
            "Thermal paste fills surface gaps.",
            "Even mounting pressure matters.",
            "Check cooler, radiator, and RAM clearance.",
            "Temperature depends on load and ambient air.",
        ),
    )


def _power(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "ca-power-0",
            "Estimate the power budget",
            "Add the sustained load of the main components, then leave headroom for peaks and future upgrades.",
            html=bar_chart(
                ["CPU", "GPU", "Board", "RAM", "Drives", "Fans"],
                [95, 220, 45, 12, 10, 10],
                active=1,
                unit="W",
                accent=AMBER,
            ),
            legend="Illustrative planning numbers only. Use manufacturer guidance and reputable reviews.",
        ),
        step(
            "ca-power-1",
            "Connectors and rails",
            "A PSU must provide the right connectors, not only enough total wattage. Avoid daisy-chaining high-power PCIe connectors beyond the cable's rating.",
            html=table(
                ["Connector", "Typical use"],
                [
                    ["24-pin ATX", "Mainboard power."],
                    ["8-pin EPS (4+4)", "CPU power; some boards need two."],
                    ["PCIe 8-pin / 12VHPWR", "Graphics card power; check the card's requirement."],
                    ["SATA power", "Drives and some accessories."],
                    ["Molex", "Legacy accessories; avoid cheap adapters."],
                ],
                highlight=2,
            ),
            legend="Cable quality and connector seating matter as much as the wattage label.",
        ),
        step(
            "ca-power-2",
            "Efficiency and safety",
            "An 80 PLUS rating describes conversion efficiency at tested loads, not build quality or maximum output.",
            html=callout(
                "Do not open the PSU",
                "Capacitors can retain a dangerous charge after unplugging. Replace a faulty unit; do not repair it yourself.",
                tone="bad",
            )
            + table(
                ["Term", "Meaning"],
                [
                    ["Rated wattage", "Maximum sustained output under stated conditions."],
                    ["Peak power", "Short-term capability; not a continuous rating."],
                    ["Modular", "Detachable cables for cleaner routing."],
                    ["Efficiency", "Useful output divided by input power."],
                ],
                highlight=0,
            ),
            legend="Buy from a reputable brand with independent reviews and protections listed.",
        ),
    ]
    return _exp(
        blueprint,
        family="power",
        title="PSU wattage, connectors, and safety",
        caption=(
            "Power planning combines an estimated load, connector requirements, and safety. "
            "The chart is an illustrative budget, not a measurement of a real system."
        ),
        alt="Illustrative component wattage chart, connector table, and PSU safety guidance.",
        steps=steps,
        lines=(
            "Estimate sustained load plus headroom.",
            "Check connector types and counts.",
            "Do not exceed cable ratings.",
            "Efficiency is not the same as build quality.",
            "Never open a power supply.",
        ),
    )


def _storage(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "ca-storage-0",
            "Compare storage types",
            "Capacity, speed, endurance, and interface all matter. The best choice depends on the workload.",
            html=table(
                ["Type", "Strength", "Trade-off"],
                [
                    ["NVMe SSD", "Very fast, low latency", "Usually more expensive per TB; heat under sustained load."],
                    ["SATA SSD", "Fast enough for most use", "Limited by SATA interface speed."],
                    ["HDD", "Low cost per TB", "Slower, mechanical, sensitive to shock."],
                    ["External drive", "Portable and easy backup", "Interface and cable reliability vary."],
                ],
                highlight=0,
            ),
            legend="Sequential speed headlines do not capture random-access performance.",
        ),
        step(
            "ca-storage-1",
            "Interface and form factor",
            "A drive must fit the board and the case, and the board must support its interface.",
            html=table(
                ["Question", "Check"],
                [
                    ["M.2 slot available?", "Key type, length, and PCIe/SATA support."],
                    ["SATA ports free?", "Cables and power connectors available."],
                    ["Boot support?", "Firmware can boot from the chosen device."],
                    ["RAID or backup?", "RAID is not a backup on its own."],
                ],
                highlight=0,
            )
            + callout("Backup rule", "Keep at least one copy on a different device and, ideally, in a different location.", tone="good"),
            legend="RAID improves availability or performance; it does not protect against deletion, ransomware, or fire.",
        ),
    ]
    return _exp(
        blueprint,
        family="storage",
        title="Storage types and interfaces",
        caption=(
            "NVMe, SATA SSD, and HDD differ in speed, cost, and endurance. "
            "Compatibility depends on the board's slots and the case, and RAID is not a backup."
        ),
        alt="Storage comparison table and interface checklist.",
        steps=steps,
        lines=(
            "NVMe is fastest; HDD is cheapest per TB.",
            "Match interface and form factor.",
            "Check firmware boot support.",
            "RAID is not a backup.",
        ),
    )


def _troubleshooting(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Observe", "subtitle": "symptom and recent changes"},
        {"title": "Power", "subtitle": "cable, switch, outlet"},
        {"title": "Display", "subtitle": "cable and input source"},
        {"title": "POST", "subtitle": "codes, LEDs, beeps"},
        {"title": "Minimal boot", "subtitle": "strip to essentials"},
        {"title": "Isolate", "subtitle": "swap one part at a time"},
    ]
    steps = [
        step(
            f"ca-trouble-{i}",
            item["title"],
            explanation,
            html=chain([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=ROSE, box_h=64, gap=16),
            legend="Change one variable at a time; otherwise you cannot tell what fixed or caused the fault.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Record the exact symptom and any recent change: new part, cable, update, or movement.",
                    "Check the obvious first: power cable, PSU switch, outlet, and front-panel header.",
                    "Confirm the monitor cable is connected to the GPU, the input source is correct, and the cable is known-good.",
                    "Use POST codes, debug LEDs, or beep patterns from the motherboard manual instead of guessing.",
                    "Reduce to CPU, one RAM stick, board, and PSU to isolate the fault.",
                    "Swap or test one component at a time, using known-good parts where possible.",
                ],
            )
        )
    ]
    steps.append(
        step(
            "ca-trouble-5",
            "Common no-display checks",
            "Most no-display faults are connection or seating problems, not dead hardware.",
            html=table(
                ["Symptom", "Check first"],
                [
                    ["Fans spin, no display", "Monitor input, cable, GPU seating, RAM seating."],
                    ["No power at all", "PSU switch, front-panel header, outlet, PSU cable."],
                    ["Beeps or debug LED", "Look up the board's code in the manual."],
                    ["Boots to firmware only", "Boot order and drive detection."],
                ],
                highlight=0,
            )
            + callout("Stop condition", "If you smell burning or see damage, disconnect power and do not retry.", tone="bad"),
            legend="Never test a suspected faulty PSU by opening it.",
        )
    )
    return _exp(
        blueprint,
        family="troubleshooting",
        title="PC troubleshooting flow",
        caption=(
            "Troubleshooting starts with observation and the obvious connections, then uses POST information and minimal-boot isolation. "
            "Change one variable at a time and stop at any sign of electrical damage."
        ),
        alt="Six-stage troubleshooting chain and a table of common no-display checks.",
        steps=steps,
        lines=(
            "Record the symptom and recent changes.",
            "Check power and display connections.",
            "Use POST codes and debug LEDs.",
            "Reduce to a minimal boot.",
            "Swap one component at a time.",
        ),
    )


def _upgrade(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    phases = [
        {"title": "Assess", "subtitle": "goal and current limit"},
        {"title": "Check", "subtitle": "compatibility and power"},
        {"title": "Back up", "subtitle": "data and settings"},
        {"title": "Install", "subtitle": "power off, ground, fit"},
        {"title": "Test", "subtitle": "POST, stability, workload"},
    ]
    steps = [
        step(
            f"ca-upgrade-{i}",
            item["title"],
            explanation,
            html=timeline([{"title": p["title"], "subtitle": p["subtitle"]} for p in phases], i, accent=TEAL),
            legend="An upgrade should solve a measured bottleneck, not just add a faster part.",
        )
        for i, (item, explanation) in enumerate(
            zip(
                phases,
                [
                    "Identify the actual bottleneck: CPU, GPU, memory capacity, storage speed, or thermals.",
                    "Check socket, memory generation, case clearance, firmware support, and PSU headroom.",
                    "Back up important data and note firmware settings before changing hardware.",
                    "Power off, unplug, ground yourself, and fit the component following the manual.",
                    "Boot, check POST and temperatures, then run a realistic workload. Keep the old part until the upgrade is proven.",
                ],
            )
        )
    ]
    return _exp(
        blueprint,
        family="upgrade",
        title="Planning and testing an upgrade",
        caption=(
            "A good upgrade follows assessment, compatibility checks, backup, installation, and testing. "
            "The goal is to remove a measured bottleneck, not to buy the fastest available part."
        ),
        alt="Five-stage upgrade process timeline.",
        steps=steps,
        lines=(
            "Identify the real bottleneck.",
            "Check compatibility and power.",
            "Back up data and settings.",
            "Ground yourself and fit the part.",
            "Test before discarding the old part.",
        ),
    )


def _peripherals(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    steps = [
        step(
            "ca-periph-0",
            "Expansion and external devices",
            "Expansion cards add capability inside the case; peripherals connect outside through ports and wireless links.",
            html=hub("PC", ["GPU", "Wi-Fi card", "USB devices", "Monitor", "Audio", "Storage"], active=-1, height=360),
            legend="Check interface, bandwidth, power, and driver support before buying.",
        ),
        step(
            "ca-periph-1",
            "Match the interface to the need",
            "The connector shape is only part of compatibility; the protocol and available bandwidth also matter.",
            html=table(
                ["Interface", "Typical use", "Watch for"],
                [
                    ["USB", "Keyboards, drives, audio", "Version, power delivery, hub quality."],
                    ["PCIe slot", "GPU, capture, network card", "Slot length, lanes, PSU power."],
                    ["DisplayPort / HDMI", "Monitors", "Version, cable, refresh rate."],
                    ["M.2", "NVMe storage or Wi-Fi", "Key type and board support."],
                ],
                highlight=0,
            ),
            legend="A physical fit does not guarantee the expected speed or feature support.",
        ),
    ]
    return _exp(
        blueprint,
        family="peripherals",
        title="Expansion cards and peripherals",
        caption=(
            "Peripherals and expansion cards extend a PC through ports and slots. "
            "Compatibility depends on interface, bandwidth, power, and drivers, not just connector shape."
        ),
        alt="Hub diagram of expansion and peripheral categories plus an interface table.",
        steps=steps,
        lines=(
            "Expansion cards fit inside; peripherals usually connect outside.",
            "Physical fit is not enough; check protocol and bandwidth.",
            "Check power and driver support.",
        ),
    )


_BUILDERS = {
    "components": _components,
    "safety": _safety,
    "assembly": _assembly,
    "compatibility": _compatibility,
    "boot": _boot,
    "cooling": _cooling,
    "power": _power,
    "storage": _storage,
    "troubleshooting": _troubleshooting,
    "upgrade": _upgrade,
    "peripherals": _peripherals,
}


class ComputerAssemblyEngine:
    """Basic educational visuals for PC assembly topics."""

    subject = "Computer Assembly"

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
                        "This engine covers component roles, safety and ESD, assembly order, compatibility, boot and firmware, "
                        "cooling, power, storage, troubleshooting, upgrades, and peripherals."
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


__all__ = ["ComputerAssemblyEngine"]
