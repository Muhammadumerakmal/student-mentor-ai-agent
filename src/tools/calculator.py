"""Safe arithmetic calculator.

The expression is parsed with Python's ``ast`` module. Only numbers and the
basic arithmetic operators are allowed. Unrestricted ``eval``/``exec`` is
NEVER used, so user text cannot run code.
"""

from __future__ import annotations

import ast
import operator

from langchain_core.tools import tool

# Limits keep the calculator fast and prevent absurd numbers.
MAX_EXPRESSION_LENGTH = 200
MAX_POWER = 1000
MAX_ABS_OPERAND = 1_000_000

_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


class CalculatorError(ValueError):
    """Raised for empty, malformed, or unsafe expressions."""


def safe_evaluate(expression: str):
    """Evaluate a simple arithmetic expression and return a number.

    Raises ``CalculatorError`` for anything that is not straightforward
    arithmetic. Never evaluates arbitrary code.
    """
    if not isinstance(expression, str) or not expression.strip():
        raise CalculatorError("Please enter a math expression.")

    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise CalculatorError("That expression is too long.")

    try:
        parsed = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise CalculatorError("That is not a valid math expression.") from error

    return _evaluate_node(parsed.body)


def _evaluate_node(node: ast.AST):
    """Recursively evaluate an allowed AST node."""
    if isinstance(node, ast.Constant):
        value = node.value
        # bool is a subclass of int, but True/False are not arithmetic.
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise CalculatorError("Only numbers are allowed.")
        return value

    if isinstance(node, ast.BinOp):
        operator_type = type(node.op)
        operation = _BINARY_OPERATORS.get(operator_type)
        if operation is None:
            raise CalculatorError("That operator is not allowed.")

        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)

        if operator_type in (ast.Div, ast.FloorDiv, ast.Mod) and right == 0:
            raise CalculatorError("Cannot divide by zero.")

        if operator_type is ast.Pow and (
            abs(right) > MAX_POWER or abs(left) > MAX_ABS_OPERAND
        ):
            raise CalculatorError("That number is too big.")

        try:
            result = operation(left, right)
        except ZeroDivisionError as error:
            raise CalculatorError("Cannot divide by zero.") from error
        except OverflowError as error:
            raise CalculatorError("That number is too big.") from error

        if isinstance(result, complex):
            raise CalculatorError("The result is not a real number.")
        return result

    if isinstance(node, ast.UnaryOp):
        operation = _UNARY_OPERATORS.get(type(node.op))
        if operation is None:
            raise CalculatorError("That operator is not allowed.")
        return operation(_evaluate_node(node.operand))

    # Names, calls, attributes, imports, comprehensions, ... are all rejected.
    raise CalculatorError("Only simple arithmetic is allowed.")


def format_result(value) -> str:
    """Format a numeric result for display."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


@tool
def calculator_tool(expression: str) -> str:
    """Evaluate a simple arithmetic expression.

    Supports numbers, parentheses, and the operators + - * / // % **.
    Returns the result as text, or a short error message.
    """
    try:
        return format_result(safe_evaluate(expression))
    except CalculatorError as error:
        return f"I couldn't calculate that: {error}"