"""Standard-library technical checks for study notes.

Generated code is **never executed**: Python examples are only syntax-checked
with ``compile``. Arithmetic uses a restricted AST evaluator with explicit
safety limits; every unsupported construct is rejected.
"""

from __future__ import annotations

import ast

MAX_EXPRESSION_LENGTH = 200
MAX_NODES = 50
MAX_DEPTH = 10
MAX_MAGNITUDE = 1e12
MAX_EXPONENT = 12

_ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.USub,
    ast.UAdd,
)


class UnsafeExpressionError(ValueError):
    """Raised when an expression is outside the safe arithmetic subset."""


def check_code_example(code: str) -> tuple[str, str]:
    """Syntax-check only; return (status, note)."""
    if not code.strip():
        return "unverified", "No code was provided."
    try:
        compile(code, "<study-notes-example>", "exec")
    except SyntaxError as exc:
        return "failed", f"Syntax error: {exc.msg} (line {exc.lineno})."
    return "syntax_checked", "Syntax checked only; the code was not executed."


def _depth_and_count(tree: ast.AST) -> tuple[int, int]:
    max_depth = 0
    count = 0
    stack: list[tuple[ast.AST, int]] = [(tree, 0)]
    while stack:
        node, depth = stack.pop()
        count += 1
        max_depth = max(max_depth, depth)
        for child in ast.iter_child_nodes(node):
            stack.append((child, depth + 1))
    return max_depth, count


def evaluate_arithmetic(expression: str) -> float:
    """Evaluate a bounded arithmetic expression; reject everything else."""
    if not isinstance(expression, str) or not expression.strip():
        raise UnsafeExpressionError("The expression is empty.")
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise UnsafeExpressionError("The expression is too long.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpressionError("The expression is not valid arithmetic.") from exc

    depth, count = _depth_and_count(tree)
    if count > MAX_NODES:
        raise UnsafeExpressionError("The expression has too many nodes.")
    if depth > MAX_DEPTH:
        raise UnsafeExpressionError("The expression is too deeply nested.")

    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise UnsafeExpressionError(f"Unsupported syntax: {type(node).__name__}.")
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise UnsafeExpressionError("Only numeric constants are allowed.")
            if abs(node.value) > MAX_MAGNITUDE:
                raise UnsafeExpressionError("A numeric constant is too large.")
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            exponent = node.right
            if not (
                isinstance(exponent, ast.Constant)
                and isinstance(exponent.value, int)
                and not isinstance(exponent.value, bool)
                and 0 <= exponent.value <= MAX_EXPONENT
            ):
                raise UnsafeExpressionError("The exponent is not allowed.")
    return _evaluate(tree.body)


def _evaluate(node: ast.AST) -> float:
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.UnaryOp):
        operand = _evaluate(node.operand)
        if isinstance(node.op, ast.USub):
            return -operand
        return operand
    if isinstance(node, ast.BinOp):
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        if isinstance(node.op, ast.Add):
            value = left + right
        elif isinstance(node.op, ast.Sub):
            value = left - right
        elif isinstance(node.op, ast.Mult):
            value = left * right
        elif isinstance(node.op, ast.Div):
            if right == 0:
                raise UnsafeExpressionError("Division by zero.")
            value = left / right
        elif isinstance(node.op, ast.Pow):
            if abs(left) > 1000:
                raise UnsafeExpressionError("The base is too large for exponentiation.")
            value = left ** right
        else:
            raise UnsafeExpressionError("Unsupported operator.")
        if abs(value) > MAX_MAGNITUDE:
            raise UnsafeExpressionError("The result is too large.")
        return value
    raise UnsafeExpressionError("Unsupported expression node.")


def check_formula(expression: str) -> tuple[str, str]:
    """Structural formula check only (symbolic correctness is not verified)."""
    text = (expression or "").strip()
    if not text:
        return "unverified", "No formula was provided."
    if len(text) > 500:
        return "failed", "The formula is too long."
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    for char in text:
        if char in "([{":
            stack.append(char)
        elif char in pairs:
            if not stack or stack.pop() != pairs[char]:
                return "failed", "The formula has unbalanced delimiters."
    if stack:
        return "failed", "The formula has unbalanced delimiters."
    return "unverified", "Formula structure checked; symbolic correctness was not verified."


def verify_expected_output(expected_output: str) -> tuple[str, str]:
    """Verify only pure arithmetic outputs; everything else stays unverified."""
    text = (expected_output or "").strip()
    if not text:
        return "unverified", "No expected output was provided."
    try:
        value = evaluate_arithmetic(text)
    except UnsafeExpressionError:
        return "unverified", "The expected output is not a pure arithmetic expression."
    return "arithmetic_verified", f"The expression evaluates to {value:g}."
