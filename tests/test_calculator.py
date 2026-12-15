"""Safe calculator tests, including hostile input. Offline only."""

import inspect

import pytest

import src.tools.calculator as calculator_module
from src.tools.calculator import (
    CalculatorError,
    calculator_tool,
    format_result,
    safe_evaluate,
)


def test_basic_arithmetic():
    assert safe_evaluate("(12+8)*3/4") == 15
    assert safe_evaluate("2**10") == 1024
    assert safe_evaluate("17 % 5") == 2


def test_float_and_unary():
    assert safe_evaluate("-3 + 1.5") == -1.5
    assert safe_evaluate("10 // 3") == 3


def test_division_by_zero_rejected():
    with pytest.raises(CalculatorError):
        safe_evaluate("12 / 0")


def test_modulo_by_zero_rejected():
    with pytest.raises(CalculatorError):
        safe_evaluate("5 % 0")


def test_names_rejected():
    with pytest.raises(CalculatorError):
        safe_evaluate("abc + 1")


def test_import_statement_rejected():
    with pytest.raises(CalculatorError):
        safe_evaluate("import os")


def test_dunder_call_rejected():
    with pytest.raises(CalculatorError):
        safe_evaluate("__import__('os')")


def test_empty_expression_rejected():
    with pytest.raises(CalculatorError):
        safe_evaluate("   ")


def test_too_long_expression_rejected():
    with pytest.raises(CalculatorError):
        safe_evaluate("1+" * 200 + "1")


def test_huge_exponent_rejected():
    with pytest.raises(CalculatorError):
        safe_evaluate("9 ** 99999")


def test_boolean_values_rejected():
    with pytest.raises(CalculatorError):
        safe_evaluate("True + 1")


def test_format_result_removes_float_artifact():
    assert format_result(15.0) == "15"
    assert format_result(2) == "2"
    assert format_result(3.5) == "3.5"


def test_tool_returns_result_string():
    assert calculator_tool.invoke({"expression": "2+2"}) == "4"


def test_tool_returns_error_string_instead_of_raising():
    result = calculator_tool.invoke({"expression": "12/0"})
    assert "divide by zero" in result.lower()


def test_module_never_uses_eval_or_exec():
    source = inspect.getsource(calculator_module)
    assert "eval(" not in source
    assert "exec(" not in source