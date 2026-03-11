"""
Safe calculator tool using Python's ast module.
Never calls eval() — parses the expression as an AST and walks it manually.
Only allows: numbers, basic arithmetic operators, and parentheses.
"""

import ast
import operator
from agents import function_tool


_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)

    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in _ALLOWED_OPERATORS:
            raise ValueError(f"Operator not allowed: {op_type.__name__}")
        left = _safe_eval(node.left)
        right = _safe_eval(node.right)
        if op_type == ast.Div and right == 0:
            raise ZeroDivisionError("Division by zero")
        return _ALLOWED_OPERATORS[op_type](left, right)

    if isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in _ALLOWED_OPERATORS:
            raise ValueError(f"Operator not allowed: {op_type.__name__}")
        return _ALLOWED_OPERATORS[op_type](_safe_eval(node.operand))

    raise ValueError(f"Unsupported expression type: {type(node).__name__}")


@function_tool
def calculator(expression: str) -> str:
    """
    Safely evaluate a mathematical expression and return the result.
    Supports: +, -, *, /, **, % and parentheses.

    Args:
        expression: A math expression string, e.g. "2 ** 32" or "(15 + 3) * 4"

    Returns:
        The result as a string, or an error message if the expression is invalid.
    """
    try:
        tree = ast.parse(expression.strip(), mode="eval")
        result = _safe_eval(tree.body)
        # Return int representation if result is a whole number
        if result == int(result):
            return str(int(result))
        return f"{result:.6g}"
    except ZeroDivisionError:
        return "Error: division by zero."
    except (ValueError, SyntaxError) as exc:
        return f"Error: {exc}"
