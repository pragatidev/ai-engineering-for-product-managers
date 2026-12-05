"""The desk's tools. The model only asks for a tool; this code decides what really runs."""
import json
from pathlib import Path

ORDERS_FILE = Path(__file__).resolve().parents[1] / "larkfield" / "orders.json"

# What the model is told about each tool. These descriptions are sent on every call, so they cost tokens too.
TOOLS = [
    {
        "name": "lookup_order",
        "description": "Look up one Larkfield order by its order number, such as LS-10421. "
                       "Returns the order's status, dates, items, prices and tracking.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "description": "The order number, such as LS-10421"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "propose_refund",
        "description": "Propose a refund for a person on the support team to review. "
                       "This does not send any money. A person approves or rejects every proposal.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "description": "The order number"},
                "amount": {"type": "number", "description": "The refund amount in US dollars"},
                "reason": {"type": "string", "description": "One sentence: why this refund fits the help pages"},
            },
            "required": ["order_id", "amount", "reason"],
        },
    },
]


def lookup_order(order_id: str) -> str:
    orders = json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
    for order in orders:
        if order["order_id"].lower() == str(order_id).strip().lower():
            return json.dumps(order)
    return json.dumps({"error": f"No order with the number {order_id}"})
