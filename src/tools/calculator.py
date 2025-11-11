"""Calculator tool for safe mathematical expression evaluation."""

import ast
import operator
import math
from typing import Any, Union
from .registry import register_tool


# Allowed operators for safe evaluation
SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
}

# Allowed functions for safe evaluation
SAFE_FUNCTIONS = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "pow": pow,
    # Math module functions
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "ceil": math.ceil,
    "floor": math.floor,
    "pi": math.pi,
    "e": math.e,
}


class SafeEvaluator:
    """Safe evaluator for mathematical expressions."""

    def __init__(self):
        """Initialize the safe evaluator."""
        self.operators = SAFE_OPERATORS
        self.functions = SAFE_FUNCTIONS

    def eval_node(self, node: ast.AST) -> Union[int, float]:
        """
        Recursively evaluate an AST node.

        Args:
            node: AST node to evaluate.

        Returns:
            Result of evaluation.

        Raises:
            ValueError: If node type is not allowed.
        """
        if isinstance(node, ast.Constant):
            # Python 3.8+ uses ast.Constant for literals
            return node.value
        elif isinstance(node, ast.Num):
            # Older Python versions use ast.Num
            return node.n
        elif isinstance(node, ast.BinOp):
            left = self.eval_node(node.left)
            right = self.eval_node(node.right)
            op_type = type(node.op)
            if op_type not in self.operators:
                raise ValueError(f"Operator {op_type.__name__} not allowed")
            return self.operators[op_type](left, right)
        elif isinstance(node, ast.UnaryOp):
            operand = self.eval_node(node.operand)
            op_type = type(node.op)
            if op_type not in self.operators:
                raise ValueError(f"Operator {op_type.__name__} not allowed")
            return self.operators[op_type](operand)
        elif isinstance(node, ast.Call):
            func_name = node.func.id if isinstance(node.func, ast.Name) else None
            if func_name not in self.functions:
                raise ValueError(f"Function {func_name} not allowed")
            args = [self.eval_node(arg) for arg in node.args]
            return self.functions[func_name](*args)
        elif isinstance(node, ast.Name):
            # Allow access to constants like pi and e
            if node.id in self.functions:
                value = self.functions[node.id]
                if not callable(value):
                    return value
            raise ValueError(f"Variable {node.id} not allowed")
        else:
            raise ValueError(f"Node type {type(node).__name__} not allowed")

    def evaluate(self, expression: str) -> Union[int, float]:
        """
        Safely evaluate a mathematical expression.

        Args:
            expression: String containing mathematical expression.

        Returns:
            Result of evaluation.

        Raises:
            ValueError: If expression is invalid or uses disallowed operations.
        """
        try:
            # Parse the expression into an AST
            tree = ast.parse(expression, mode='eval')
            # Evaluate the AST
            result = self.eval_node(tree.body)
            return result
        except SyntaxError as e:
            raise ValueError(f"Invalid syntax: {str(e)}") from e
        except Exception as e:
            raise ValueError(f"Evaluation error: {str(e)}") from e


# Global evaluator instance
_evaluator = SafeEvaluator()


@register_tool(
    name="calculator",
    description="Performs safe mathematical calculations. Supports basic arithmetic (+, -, *, /, //, %, **), "
                "common functions (sqrt, sin, cos, tan, log, exp, abs, round, min, max, sum), "
                "and constants (pi, e). Example: '2 + 2', 'sqrt(16)', 'sin(pi/2)', 'log(100, 10)'",
    parameters={
        "expression": {
            "type": "string",
            "description": "The mathematical expression to evaluate. Must use only allowed operators and functions."
        }
    }
)
def calculator(expression: str) -> str:
    """
    Safely evaluate a mathematical expression.

    Args:
        expression: Mathematical expression to evaluate.

    Returns:
        String containing the result.

    Examples:
        >>> calculator("2 + 2")
        "4"
        >>> calculator("sqrt(16)")
        "4.0"
        >>> calculator("sin(pi/2)")
        "1.0"
    """
    try:
        result = _evaluator.evaluate(expression)
        # Format the result nicely
        if isinstance(result, float) and result.is_integer():
            return str(int(result))
        elif isinstance(result, float):
            # Round to reasonable precision
            return f"{result:.10g}"
        return str(result)
    except ValueError as e:
        return f"Error: {str(e)}"
    except ZeroDivisionError:
        return "Error: Division by zero"
    except Exception as e:
        return f"Error: Unexpected error during calculation: {str(e)}"
