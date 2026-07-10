import ast
import operator

from langchain_core.tools import tool

from app.database import SessionLocal, Expense

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def _eval_node(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("Unsupported or unsafe expression")


@tool
def calculator(expression: str) -> str:
    """Evaluate a basic arithmetic expression, e.g. '1200 + 450.5 * 2'. Supports + - * / only."""
    tree = ast.parse(expression, mode="eval").body
    return str(_eval_node(tree))


@tool
def add_expense(amount: float, category: str, description: str = "") -> str:
    """Record a new expense with an amount, a category (e.g. food, travel, shopping, bills), and an optional description."""
    db = SessionLocal()
    try:
        expense = Expense(amount=amount, category=category, description=description)
        db.add(expense)
        db.commit()
        return f"Recorded expense of {amount} under '{category}'."
    finally:
        db.close()


@tool
def query_expenses(category: str = "") -> str:
    """Get the total spend and a list of expenses, optionally filtered by category. Pass an empty string for all categories."""
    db = SessionLocal()
    try:
        query = db.query(Expense)
        if category:
            query = query.filter(Expense.category == category)
        expenses = query.order_by(Expense.created_at.desc()).all()

        if not expenses:
            return "No expenses found."

        total = sum(e.amount for e in expenses)
        lines = [f"- {e.amount} | {e.category} | {e.description}" for e in expenses]
        return f"Total: {total}\n" + "\n".join(lines)
    finally:
        db.close()


ALL_TOOLS = [calculator, add_expense, query_expenses]
