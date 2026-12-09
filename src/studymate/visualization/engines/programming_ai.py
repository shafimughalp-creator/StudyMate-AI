"""Programming for AI visual engine (Phase 6).

Deterministic, hand-authored execution traces for representative Python topics.
Nothing here executes user code: the engine draws a fixed teaching trace and
never claims to be a full interpreter.
"""

from __future__ import annotations

from dataclasses import dataclass

from studymate.analysis.models import TopicAnalysis
from studymate.visualization.engines.common import (
    contains_any,
    esc,
    has_token,
    norm,
    outline,
    scene_experience,
    step,
    unsupported_experience,
    unsupported_family,
)
from studymate.visualization.engines.scene import bar_chart, callout, table
from studymate.visualization.models import VisualExperienceSpec

_UNSUPPORTED: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Machine Learning Workflows", ("machine learning", "ml workflow", "model training", "feature engineering", "model evaluation", "neural network", "deep learning", "transformer", "gradient descent", "pytorch", "tensorflow")),
    ("Concurrency / Async Runtime", ("asyncio", "threading", "multiprocessing", "concurrent futures", "event loop internals")),
    ("Advanced Metaprogramming", ("metaclass", "descriptor protocol", "decorator internals", "code generation")),
    ("C Extension / CPython Internals", ("cpython internals", "c extension", "bytecode compiler", "memory allocator")),
)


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
        " ".join(blueprint.technical_content.programming),
    ]
    return norm(" ".join(parts))


@dataclass(frozen=True)
class _Trace:
    family: str
    title: str
    filename: str
    code: str
    caption: str
    outline: tuple[str, ...]
    frames: tuple[dict, ...]


def _code_html(
    code: str,
    *,
    filename: str,
    line: int,
    variables: dict[str, str],
    output: str,
    stack: list[str],
    changed: set[str],
    note: str,
) -> str:
    code_lines = []
    for number, source in enumerate(code.splitlines(), start=1):
        current = " cur" if number == line else ""
        code_lines.append(
            f'<span class="codeline{current}"><span class="ln">{number}</span>{esc(source) or "&nbsp;"}</span>'
        )
    var_lines = []
    for name, value in variables.items():
        cls = ' class="chg"' if name in changed else ""
        var_lines.append(f'<div><span{cls}>{esc(name)}</span> = {esc(value)}</div>')
    if not var_lines:
        var_lines.append('<div class="muted">No variables yet.</div>')
    stack_text = " -> ".join(esc(frame) for frame in reversed(stack)) if stack else "empty (module level)"
    return (
        '<div class="scene-grid">'
        '<div class="codebox"><div class="codetitle"><span>' + esc(filename) + '</span>'
        '<span>line ' + str(line) + "</span></div><pre>" + "".join(code_lines) + "</pre></div>"
        '<div class="sidecol">'
        '<div class="panel2"><h4>Variables (current state)</h4><div class="varlist">'
        + "".join(var_lines)
        + "</div></div>"
        '<div class="panel2"><h4>Call stack</h4><div class="stacklist">' + stack_text + "</div></div>"
        '<div class="panel2"><h4>Program output</h4><pre class="outbox">' + esc(output or "(no output yet)") + "</pre></div>"
        '<div class="muted">' + esc(note) + "</div>"
        "</div></div>"
    )


def _experience(blueprint: TopicAnalysis, trace: _Trace) -> VisualExperienceSpec:
    steps = []
    previous: dict[str, str] = {}
    for index, frame in enumerate(trace.frames):
        variables = dict(frame["variables"])
        changed = {key for key, value in variables.items() if previous.get(key) != value}
        steps.append(
            step(
                f"pfai-{trace.family}-{index}",
                frame["title"],
                frame["explanation"],
                html=_code_html(
                    trace.code,
                    filename=trace.filename,
                    line=frame["line"],
                    variables=variables,
                    output=frame.get("output", ""),
                    stack=list(frame.get("stack", [])),
                    changed=changed,
                    note=frame.get("note", "Teaching trace: the code is fixed sample code, not user input."),
                ),
                note=frame.get("note", ""),
                legend="Left: source with the current line highlighted. Right: live variable state, call stack, and output for this step.",
                extra={"stack": list(frame.get("stack", []))},
            )
        )
        previous = variables
    return scene_experience(
        blueprint,
        experience_id=f"pfai-{trace.family}",
        title=trace.title,
        caption=trace.caption,
        alt_text=f"Step-by-step Python execution trace for {trace.title.lower()}.",
        outline_text=outline(trace.outline),
        steps=steps,
        family=trace.family,
        speed_ms=1400,
    )


def _trace_variables() -> _Trace:
    code = 'name = "Ada"\nage = 20\nis_student = True\nage = age + 1'
    frames = (
        {"title": "Create name", "explanation": "A string literal is assigned to the variable name.", "line": 1,
         "variables": {"name": "\"Ada\"  (str)"}},
        {"title": "Create age", "explanation": "An integer literal is assigned to age.", "line": 2,
         "variables": {"name": "\"Ada\"  (str)", "age": "20  (int)"}},
        {"title": "Create is_student", "explanation": "True is a boolean value, a separate built-in type.", "line": 3,
         "variables": {"name": "\"Ada\"  (str)", "age": "20  (int)", "is_student": "True  (bool)"}},
        {"title": "Update age", "explanation": "The right side is evaluated first (20 + 1), then assigned back to age.", "line": 4,
         "variables": {"name": "\"Ada\"  (str)", "age": "21  (int)", "is_student": "True  (bool)"}},
    )
    return _Trace(
        "variables", "Python variables and data types", "variables.py", code,
        "Step through variable creation and update. Each value is shown with its Python type so type changes are visible.",
        ("Assignment stores a value under a name.", "The right-hand side is evaluated before assignment.",
         "int, float, str, and bool are distinct built-in types."),
        frames,
    )


def _trace_operators() -> _Trace:
    code = "x = 7\ny = 3\ntotal = x + y\nproduct = x * y\nquotient = x / y\nis_larger = x > y"
    frames = (
        {"title": "Assign x and y", "explanation": "Two integers are stored before evaluating expressions.", "line": 2,
         "variables": {"x": "7  (int)", "y": "3  (int)"}},
        {"title": "Addition", "explanation": "x + y evaluates to 10 and is stored in total.", "line": 3,
         "variables": {"x": "7  (int)", "y": "3  (int)", "total": "10  (int)"}},
        {"title": "Multiplication", "explanation": "x * y evaluates to 21 and is stored in product.", "line": 4,
         "variables": {"x": "7  (int)", "y": "3  (int)", "total": "10  (int)", "product": "21  (int)"}},
        {"title": "Division returns a float", "explanation": "In Python 3, / always produces a float: 7 / 3 is 2.333...", "line": 5,
         "variables": {"x": "7  (int)", "y": "3  (int)", "total": "10  (int)", "product": "21  (int)", "quotient": "2.3333333333333335  (float)"}},
        {"title": "Comparison returns a bool", "explanation": "7 > 3 is True. Comparisons produce booleans, not numbers.", "line": 6,
         "variables": {"x": "7  (int)", "y": "3  (int)", "total": "10  (int)", "product": "21  (int)", "quotient": "2.3333333333333335  (float)", "is_larger": "True  (bool)"}},
    )
    return _Trace(
        "operators", "Operators and expressions", "operators.py", code,
        "Follow how arithmetic and comparison operators build new values and how result types change.",
        ("Evaluate the right-hand expression before assigning.", "Integer division with / returns a float.",
         "Comparison operators return True or False."),
        frames,
    )


def _trace_conditionals() -> _Trace:
    code = 'score = 72\nif score >= 50:\n    result = "pass"\nelse:\n    result = "fail"\nprint(result)'
    frames = (
        {"title": "Start with a score", "explanation": "score holds 72 before the conditional runs.", "line": 1,
         "variables": {"score": "72  (int)"}},
        {"title": "Test the condition", "explanation": "72 >= 50 is True, so the if branch will run and the else branch is skipped.", "line": 2,
         "variables": {"score": "72  (int)"}},
        {"title": "Run the if branch", "explanation": "Because the condition was True, result is assigned \"pass\".", "line": 3,
         "variables": {"score": "72  (int)", "result": "\"pass\"  (str)"}},
        {"title": "Else branch skipped", "explanation": "Only one branch of an if/else statement executes.", "line": 5,
         "variables": {"score": "72  (int)", "result": "\"pass\"  (str)"}},
        {"title": "Print the result", "explanation": "print writes the current value of result to the output.", "line": 6,
         "variables": {"score": "72  (int)", "result": "\"pass\"  (str)"}, "output": "pass"},
    )
    return _Trace(
        "conditionals", "Conditional statements (if / else)", "grades.py", code,
        "Trace how a condition selects exactly one branch and how the chosen branch changes program state.",
        ("Evaluate the condition to True or False.", "Run only the matching branch.", "Use the resulting variable after the branch."),
        frames,
    )


def _trace_loops() -> _Trace:
    code = "total = 0\nfor i in range(1, 4):\n    total = total + i\nprint(total)"
    frames = (
        {"title": "Initialise total", "explanation": "total starts at 0 before the loop.", "line": 1,
         "variables": {"total": "0  (int)"}},
        {"title": "First iteration (i = 1)", "explanation": "range(1, 4) begins at 1. total becomes 0 + 1 = 1.", "line": 3,
         "variables": {"total": "1  (int)", "i": "1  (int)"}},
        {"title": "Second iteration (i = 2)", "explanation": "The loop body runs again: total becomes 1 + 2 = 3.", "line": 3,
         "variables": {"total": "3  (int)", "i": "2  (int)"}},
        {"title": "Third iteration (i = 3)", "explanation": "total becomes 3 + 3 = 6. range stops before 4.", "line": 3,
         "variables": {"total": "6  (int)", "i": "3  (int)"}},
        {"title": "Loop finished", "explanation": "After the last iteration the loop ends and execution continues.", "line": 4,
         "variables": {"total": "6  (int)", "i": "3  (int)"}},
        {"title": "Print total", "explanation": "The final total is printed.", "line": 4,
         "variables": {"total": "6  (int)", "i": "3  (int)"}, "output": "6"},
    )
    return _Trace(
        "loops", "Loop execution (for loop)", "loop_total.py", code,
        "Step through each loop iteration and watch the accumulator update before the final print.",
        ("range(1, 4) yields 1, 2, 3 (stop value is excluded).", "The body repeats once per value.",
         "The accumulator keeps state across iterations."),
        frames,
    )


def _trace_functions() -> _Trace:
    code = "def add(a, b):\n    result = a + b\n    return result\n\nx = add(3, 4)\nprint(x)"
    frames = (
        {"title": "Define the function", "explanation": "Defining a function creates it but does not run its body.", "line": 1,
         "variables": {}},
        {"title": "Call add(3, 4)", "explanation": "Arguments are bound to parameters: a = 3, b = 4. The call is pushed on the stack.", "line": 5,
         "variables": {"a": "3  (int)", "b": "4  (int)"}, "stack": ["add(3, 4)"]},
        {"title": "Compute result", "explanation": "Inside the function, result becomes 3 + 4 = 7.", "line": 2,
         "variables": {"a": "3  (int)", "b": "4  (int)", "result": "7  (int)"}, "stack": ["add(3, 4)"]},
        {"title": "Return to caller", "explanation": "return sends 7 back to the call site and removes the frame from the stack.", "line": 3,
         "variables": {"a": "3  (int)", "b": "4  (int)", "result": "7  (int)"}, "stack": ["add(3, 4)"]},
        {"title": "Store the return value", "explanation": "The returned value is assigned to x.", "line": 5,
         "variables": {"x": "7  (int)"}},
        {"title": "Print x", "explanation": "The caller prints the returned value.", "line": 6,
         "variables": {"x": "7  (int)"}, "output": "7"},
    )
    return _Trace(
        "functions", "Function calls and returns", "add.py", code,
        "Follow the call stack: arguments enter the function, the body runs, and the return value travels back to the caller.",
        ("Calling a function pushes a stack frame.", "Parameters are local to that frame.",
         "return sends a value back and pops the frame."),
        frames,
    )


def _trace_recursion() -> _Trace:
    code = "def factorial(n):\n    if n <= 1:\n        return 1\n    return n * factorial(n - 1)\n\nresult = factorial(3)\nprint(result)"
    frames = (
        {"title": "Call factorial(3)", "explanation": "n = 3. The base case is not met, so the function needs a recursive call.", "line": 1,
         "variables": {"n": "3  (int)"}, "stack": ["factorial(3)"]},
        {"title": "Base case not reached", "explanation": "3 <= 1 is False, so execution continues to the recursive line.", "line": 2,
         "variables": {"n": "3  (int)"}, "stack": ["factorial(3)"]},
        {"title": "Recurse with n = 2", "explanation": "factorial(3) calls factorial(2). A new frame is added.", "line": 4,
         "variables": {"n": "2  (int)"}, "stack": ["factorial(3)", "factorial(2)"]},
        {"title": "Recurse with n = 1", "explanation": "factorial(2) calls factorial(1), adding a third frame.", "line": 4,
         "variables": {"n": "1  (int)"}, "stack": ["factorial(3)", "factorial(2)", "factorial(1)"]},
        {"title": "Base case returns 1", "explanation": "1 <= 1 is True, so factorial(1) returns 1 without another call.", "line": 3,
         "variables": {"n": "1  (int)"}, "stack": ["factorial(3)", "factorial(2)", "factorial(1)"]},
        {"title": "Unwind: 2 * 1", "explanation": "factorial(2) receives 1 and returns 2 * 1 = 2.", "line": 4,
         "variables": {"n": "2  (int)"}, "stack": ["factorial(3)", "factorial(2)"]},
        {"title": "Unwind: 3 * 2", "explanation": "factorial(3) receives 2 and returns 3 * 2 = 6.", "line": 4,
         "variables": {"n": "3  (int)"}, "stack": ["factorial(3)"]},
        {"title": "Store and print", "explanation": "The final return value is assigned to result and printed.", "line": 6,
         "variables": {"result": "6  (int)"}, "output": "6"},
    )
    return _Trace(
        "recursion", "Recursion and the call stack", "factorial.py", code,
        "Watch the call stack grow to the base case, then unwind as each frame returns its value.",
        ("Each recursive call adds a stack frame.", "The base case stops the recursion.",
         "Frames unwind in reverse order, multiplying results."),
        frames,
    )


def _trace_collections() -> _Trace:
    code = 'nums = [10, 20, 30]\nnums.append(40)\nnums[1] = 25\nlast = nums.pop()\nstudent = {"name": "Ada", "age": 20}\nstudent["age"] = 21'
    frames = (
        {"title": "Create a list", "explanation": "A list holds ordered, mutable elements.", "line": 1,
         "variables": {"nums": "[10, 20, 30]"}},
        {"title": "Append 40", "explanation": "append adds to the end of the same list object.", "line": 2,
         "variables": {"nums": "[10, 20, 30, 40]"}},
        {"title": "Replace index 1", "explanation": "Lists are mutable: index 1 changes from 20 to 25.", "line": 3,
         "variables": {"nums": "[10, 25, 30, 40]"}},
        {"title": "Pop the last element", "explanation": "pop() removes and returns the last element, 40.", "line": 4,
         "variables": {"nums": "[10, 25, 30]", "last": "40  (int)"}},
        {"title": "Create a dictionary", "explanation": "A dict maps keys to values with fast key lookup.", "line": 5,
         "variables": {"nums": "[10, 25, 30]", "last": "40  (int)", "student": "{'name': 'Ada', 'age': 20}"}},
        {"title": "Update a dictionary key", "explanation": "Assigning to an existing key replaces its value.", "line": 6,
         "variables": {"nums": "[10, 25, 30]", "last": "40  (int)", "student": "{'name': 'Ada', 'age': 21}"}},
    )
    return _Trace(
        "collections", "Lists and dictionaries", "collections_demo.py", code,
        "See list mutation and dictionary updates in place, and how pop returns a removed value.",
        ("Lists keep order and allow index assignment.", "append/pop change the list length.",
         "Dictionaries map keys to values; assigning an existing key updates it."),
        frames,
    )


def _trace_classes() -> _Trace:
    code = 'class Student:\n    def __init__(self, name, age):\n        self.name = name\n        self.age = age\n\n    def birthday(self):\n        self.age += 1\n        return self.age\n\ns = Student("Ada", 20)\nnew_age = s.birthday()'
    frames = (
        {"title": "Define the class", "explanation": "The class describes attributes and methods; no object exists yet.", "line": 1,
         "variables": {}},
        {"title": "Instantiate Student", "explanation": "__init__ runs and stores name and age on the new object s.", "line": 10,
         "variables": {"s": "Student(name='Ada', age=20)"}, "stack": ["Student.__init__()"]},
        {"title": "Call the method", "explanation": "s.birthday() runs with self bound to s. The method reads and updates the object's age.", "line": 7,
         "variables": {"s": "Student(name='Ada', age=20)", "self": "Student(name='Ada', age=20)"}, "stack": ["s.birthday()"]},
        {"title": "Return the new age", "explanation": "age becomes 21 and the method returns it. The object keeps the new state.", "line": 8,
         "variables": {"s": "Student(name='Ada', age=21)", "self": "Student(name='Ada', age=21)"}, "stack": ["s.birthday()"]},
        {"title": "Store the return value", "explanation": "The caller stores the returned integer in new_age.", "line": 11,
         "variables": {"s": "Student(name='Ada', age=21)", "new_age": "21  (int)"}},
    )
    return _Trace(
        "classes", "Classes and objects", "student.py", code,
        "Follow object creation through __init__, then a method call that mutates the object's state and returns a value.",
        ("A class is a template; an instance holds its own attributes.", "__init__ initialises the new object.",
         "Methods receive self, the specific object they act on."),
        frames,
    )


def _trace_exceptions() -> _Trace:
    code = 'values = [10, 0]\ntry:\n    result = values[0] / values[1]\nexcept ZeroDivisionError:\n    result = "undefined"\nprint(result)'
    frames = (
        {"title": "Prepare values", "explanation": "The list contains a zero divisor, which will cause an error.", "line": 1,
         "variables": {"values": "[10, 0]"}},
        {"title": "Enter the try block", "explanation": "Code in try is attempted; an exception can be caught.", "line": 2,
         "variables": {"values": "[10, 0]"}},
        {"title": "Division raises an error", "explanation": "10 / 0 raises ZeroDivisionError before result is assigned.", "line": 3,
         "variables": {"values": "[10, 0]"}, "note": "Exception raised: ZeroDivisionError"},
        {"title": "Catch the exception", "explanation": "The matching except block runs instead of crashing the program.", "line": 5,
         "variables": {"values": "[10, 0]", "result": "\"undefined\"  (str)"}, "note": "ZeroDivisionError handled"},
        {"title": "Print the fallback value", "explanation": "Execution continues normally after the handled error.", "line": 6,
         "variables": {"values": "[10, 0]", "result": "\"undefined\"  (str)"}, "output": "undefined"},
    )
    return _Trace(
        "exceptions", "Exceptions and error handling", "safe_divide.py", code,
        "See how try/except converts a runtime error into a controlled fallback instead of a crash.",
        ("try runs code that might fail.", "A matching except block handles the error type.",
         "Execution continues after a handled exception."),
        frames,
    )


def _trace_files() -> _Trace:
    code = 'with open("notes.txt", "r") as f:\n    lines = f.readlines()\nprint(len(lines))'
    frames = (
        {"title": "Open the file (simulated)", "explanation": "The with block opens a file handle and will close it automatically. This is a simulated file for teaching, not a real disk read.", "line": 1,
         "variables": {"f": "<file handle>  (simulated)"}, "note": "Simulated file contents: two lines"},
        {"title": "Read all lines", "explanation": "readlines returns a list of strings, one per line.", "line": 2,
         "variables": {"f": "<file handle>  (simulated)", "lines": "['alpha\\n', 'beta\\n']"}},
        {"title": "File closes automatically", "explanation": "At the end of the with block the file is closed for you.", "line": 3,
         "variables": {"f": "<closed file>", "lines": "['alpha\\n', 'beta\\n']"}},
        {"title": "Print the line count", "explanation": "len(lines) counts two entries, so the output is 2.", "line": 3,
         "variables": {"f": "<closed file>", "lines": "['alpha\\n', 'beta\\n']"}, "output": "2"},
    )
    return _Trace(
        "files", "File reading with a context manager", "read_notes.py", code,
        "A simulated file trace shows the handle, the returned lines, and why with closes the file.",
        ("with opens a file and closes it automatically.", "readlines returns a list of line strings.",
         "The visual uses simulated content; no real file is accessed."),
        frames,
    )


def _trace_algorithm() -> _Trace:
    code = 'numbers = [4, 9, 2, 7]\ntarget = 7\nfor i, value in enumerate(numbers):\n    if value == target:\n        print("found at", i)\n        break'
    frames = (
        {"title": "Prepare the search", "explanation": "The list and target are fixed inputs for this trace.", "line": 2,
         "variables": {"numbers": "[4, 9, 2, 7]", "target": "7  (int)"}},
        {"title": "Check index 0", "explanation": "4 is not equal to 7, so the loop continues.", "line": 3,
         "variables": {"numbers": "[4, 9, 2, 7]", "target": "7  (int)", "i": "0  (int)", "value": "4  (int)"}},
        {"title": "Check index 1", "explanation": "9 is not equal to 7, so the loop continues.", "line": 3,
         "variables": {"numbers": "[4, 9, 2, 7]", "target": "7  (int)", "i": "1  (int)", "value": "9  (int)"}},
        {"title": "Check index 2", "explanation": "2 is not equal to 7, so the loop continues.", "line": 3,
         "variables": {"numbers": "[4, 9, 2, 7]", "target": "7  (int)", "i": "2  (int)", "value": "2  (int)"}},
        {"title": "Match found at index 3", "explanation": "7 equals the target. The program prints the index and breaks out of the loop.", "line": 4,
         "variables": {"numbers": "[4, 9, 2, 7]", "target": "7  (int)", "i": "3  (int)", "value": "7  (int)"}},
        {"title": "Print and stop", "explanation": "break prevents any further iterations.", "line": 5,
         "variables": {"numbers": "[4, 9, 2, 7]", "target": "7  (int)", "i": "3  (int)", "value": "7  (int)"}, "output": "found at 3"},
    )
    return _Trace(
        "algorithm", "Linear search execution", "linear_search.py", code,
        "Trace an algorithm line by line: compare each element, find the target, then stop early with break.",
        ("enumerate gives both index and value.", "Compare each value with the target.",
         "break stops the loop once the target is found."),
        frames,
    )


def _dataframe_experience(blueprint: TopicAnalysis) -> VisualExperienceSpec:
    """Conceptual NumPy/pandas scene using simulated tabular data (no real file or library call)."""
    rows = [
        ["Ada", "88", "yes"],
        ["Ben", "64", "no"],
        ["Chen", "91", "yes"],
        ["Dana", "72", "yes"],
    ]
    steps = [
        step(
            "pfai-dataframes-0",
            "A table is a dataset",
            "A DataFrame is a labelled table with rows and named columns. This walkthrough uses a small simulated dataset, not a real file or a live library call.",
            html=table(["Student", "Score", "Passed"], rows, highlight=-1)
            + callout("Simulated data", "Values are fixed for teaching. No real student data is read or stored.", tone="info"),
            note="Simulated dataset",
            legend="Rows are observations; columns are variables with a shared index.",
        ),
        step(
            "pfai-dataframes-1",
            "Select a column",
            "Selecting one column gives a Series: the same row index with a single variable. Selecting several columns keeps a DataFrame.",
            html=table(["Student", "Score"], [row[:2] for row in rows], highlight=1)
            + callout("Column access", "The column name is the label; the index still identifies each row.", tone="good"),
            legend="A Series has one dtype; a DataFrame can mix dtypes across columns.",
        ),
        step(
            "pfai-dataframes-2",
            "Filter rows with a condition",
            "A boolean condition keeps only matching rows. The original table is unchanged unless the result is assigned.",
            html=table(
                ["Student", "Score", "Passed"],
                [row for row in rows if row[2] == "yes"],
                highlight=0,
            )
            + callout("Boolean mask", "Score >= 70 is evaluated per row; only True rows survive the filter.", tone="info"),
            legend="Filtering returns a new object; it does not edit the source data in place.",
        ),
        step(
            "pfai-dataframes-3",
            "Aggregate and compare",
            "Aggregation reduces a column to a summary such as a mean. Always check what the summary hides.",
            html=bar_chart(
                [row[0] for row in rows],
                [float(row[1]) for row in rows],
                active=0,
                unit="",
                accent="#7dd3fc",
            )
            + callout("Mean score", "The four scores average 78.75. The mean alone does not show the spread or the pass rate.", tone="warn"),
            legend="A group-by would compute a summary per category instead of one overall value.",
        ),
    ]
    return scene_experience(
        blueprint,
        experience_id="pfai-dataframes",
        title="Tabular data with pandas-style operations",
        caption=(
            "A conceptual walkthrough of DataFrame operations: view a table, select a column, filter rows, and aggregate. "
            "The dataset is simulated; no library is executed and no real data is accessed."
        ),
        alt_text="Simulated table walkthrough for DataFrame column selection, filtering, and aggregation.",
        outline_text=outline(
            [
                "A DataFrame is a labelled table of rows and columns.",
                "Selecting a column returns a Series.",
                "A boolean condition filters rows.",
                "Aggregation summarises a column.",
                "The dataset is simulated for teaching.",
            ]
        ),
        steps=steps,
        family="dataframes",
        speed_ms=1500,
    )


_TRACES = (
    (_trace_recursion, ("recursion", "recursive", "factorial")),
    (_trace_functions, ("function", "parameter", "argument", "return value", "def ", "call stack", "module")),
    (_trace_classes, ("object-oriented", "object oriented", "inheritance")),
    (_trace_exceptions, ("exception", "try except", "try/except", "error handling", "debug", "debugging")),
    (_trace_files, ("file handling", "read file", "write file", "file operations", "context manager", "open file")),
    (_trace_collections, ("data structures in python",)),
    (_trace_loops, ("loop", "for loop", "while loop", "iteration", "range(", "iterate")),
    (_trace_conditionals, ("conditional", "if statement", "if else", "if/else", "branch", "decision structure")),
    (_trace_operators, ("operator", "expression", "arithmetic", "comparison operator", "precedence")),
    (_trace_algorithm, ("linear search", "binary search", "search algorithm", "sorting algorithm", "algorithm execution")),
    (_trace_variables, ("variable", "data type", "datatype", "type conversion", "casting", "python basics", "python fundamentals", "programming fundamentals", "syntax", "string", "integer", "float", "boolean")),
)

# Single-word needles matched as whole tokens to avoid traps such as "set" in
# "datasets", "oop" in "loops", or "class" in "classification".
_TOKEN_NEEDLES: dict[str, tuple[str, ...]] = {
    "classes": ("class", "classes", "oop", "method", "methods", "instance", "instances", "object"),
    "collections": ("list", "lists", "dict", "dictionary", "dictionaries", "tuple", "tuples", "set", "sets", "collection", "collections"),
}

_DATAFRAME_NEEDLES = ("numpy", "pandas", "dataframe", "data frame", "csv data", "tabular data")


def _trace_builders() -> dict[str, object]:
    return {builder.__name__.replace("_trace_", ""): builder for builder, _ in _TRACES}


class ProgrammingAIEngine:
    """Python execution-flow engine with fixed, safe teaching traces."""

    subject = "Programming for AI"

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
                        "This engine visualises core Python execution flow (variables, control flow, functions, "
                        "collections, classes, exceptions, files, and simple algorithms)."
                    ),
                )
            ]
        if family == "dataframes":
            return [_dataframe_experience(blueprint)]
        builder = _trace_builders().get(family)
        if builder is not None:
            return [_experience(blueprint, builder())]
        return []

    def _family(self, blueprint: TopicAnalysis) -> str | None:
        original = norm(blueprint.original_topic)
        unsupported = unsupported_family(original, _UNSUPPORTED)
        if unsupported:
            return unsupported
        if not original:
            return None
        if contains_any(original, *_DATAFRAME_NEEDLES):
            return "dataframes"
        for builder, needles in _TRACES:
            name = builder.__name__.replace("_trace_", "")
            token_hit = name in _TOKEN_NEEDLES and has_token(original, *_TOKEN_NEEDLES[name])
            if token_hit or contains_any(original, *needles):
                return name
        # Unsupported families mentioned only in the blueprint must not become a
        # misleading supported trace; detect them from the interpreted/full text.
        return unsupported_family(norm(blueprint.interpreted_topic), _UNSUPPORTED) or unsupported_family(
            _blueprint_text(blueprint), _UNSUPPORTED
        )


__all__ = ["ProgrammingAIEngine"]
