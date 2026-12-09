"""Tests for standard-library technical checks (no code execution)."""

from __future__ import annotations

import pytest

from studymate.notes.technical import (
    UnsafeExpressionError,
    check_code_example,
    check_formula,
    evaluate_arithmetic,
    verify_expected_output,
)


def test_code_example_is_syntax_checked_only() -> None:
    status, note = check_code_example("def f(x):\n    return x + 1")
    assert status == "syntax_checked"
    assert "not executed" in note.lower()


def test_invalid_code_is_reported_failed() -> None:
    status, note = check_code_example("def broken(:\n    pass")
    assert status == "failed"
    assert "syntax" in note.lower()


def test_code_is_never_executed() -> None:
    marker = "open('should-not-exist.txt', 'w')"
    status, _note = check_code_example(marker)
    assert status == "syntax_checked"
    import pathlib

    assert not pathlib.Path("should-not-exist.txt").exists()


@pytest.mark.parametrize(
    "expression,expected",
    [("1 + 2", 3.0), ("(2 + 3) * 4", 20.0), ("2 ** 3", 8.0), ("-5 + 2", -3.0), ("10 / 4", 2.5)],
)
def test_valid_arithmetic_evaluates(expression, expected) -> None:
    assert evaluate_arithmetic(expression) == expected


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').system('dir')",
        "open('x')",
        "a + 1",
        "value.attr",
        "items[0]",
        "[x for x in range(3)]",
        "'text' + 'more'",
        "True + 1",
        "lambda: 1",
    ],
)
def test_forbidden_nodes_are_rejected(expression) -> None:
    with pytest.raises(UnsafeExpressionError):
        evaluate_arithmetic(expression)


def test_over_long_expression_is_rejected() -> None:
    with pytest.raises(UnsafeExpressionError):
        evaluate_arithmetic("1 + " * 100 + "1")


def test_too_many_nodes_is_rejected() -> None:
    expression = " + ".join(["1"] * 30)
    with pytest.raises(UnsafeExpressionError):
        evaluate_arithmetic(expression)


def test_excessive_depth_is_rejected() -> None:
    expression = "1"
    for _ in range(12):
        expression = f"({expression} + 1)"
    with pytest.raises(UnsafeExpressionError):
        evaluate_arithmetic(expression)


def test_large_magnitude_constant_is_rejected() -> None:
    with pytest.raises(UnsafeExpressionError):
        evaluate_arithmetic("10 ** 10 * 10 ** 10")


def test_dangerous_exponentiation_is_rejected() -> None:
    with pytest.raises(UnsafeExpressionError):
        evaluate_arithmetic("9 ** 9 ** 9")
    with pytest.raises(UnsafeExpressionError):
        evaluate_arithmetic("2 ** 100")


def test_division_by_zero_is_safe() -> None:
    with pytest.raises(UnsafeExpressionError):
        evaluate_arithmetic("1 / 0")


def test_formula_checks_structure_only() -> None:
    status, note = check_formula("T(n) = 2T(n/2) + O(n)")
    assert status == "unverified"
    assert "not verified" in note.lower()


def test_unbalanced_formula_fails() -> None:
    status, _note = check_formula("T(n = 2T(n/2)")
    assert status == "failed"


def test_expected_output_verifies_only_pure_arithmetic() -> None:
    assert verify_expected_output("2 + 3")[0] == "arithmetic_verified"
    assert verify_expected_output("Hello, world")[0] == "unverified"
