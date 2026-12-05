import json
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()


def check_order_status(order_id: str) -> str:
    """Fetches real order details from Neon PostgreSQL."""
    conn = psycopg.connect(os.environ["DATABASE_URL"])
    row = conn.execute(
        """
        SELECT order_id, customer_name, product_name, amount_ngn, status, days_since_delivery, has_protector
        FROM orders
        WHERE UPPER(order_id) = UPPER(%s)
        """,
        (order_id.strip(),),
    ).fetchone()
    conn.close()

    if not row:
        return json.dumps({"found": False, "error": f"Order {order_id} was not found."})

    return json.dumps(
        {
            "found": True,
            "order_id": row[0],
            "customer_name": row[1],
            "product_name": row[2],
            "amount_ngn": row[3],
            "status": row[4],
            "days_since_delivery": row[5],
            "has_protector": row[6],
        }
    )


def check_return_eligibility(order_id: str, is_damaged_or_stained: bool = False) -> str:
    """Enforces Axon's 30-night trial & hygiene return rules deterministically."""
    order_data = json.loads(check_order_status(order_id))
    if not order_data.get("found"):
        return json.dumps({"eligible": False, "reason": order_data["error"]})

    if order_data["status"] != "DELIVERED":
        return json.dumps(
            {
                "eligible": False,
                "reason": f"Order is currently {order_data['status']} and has not been delivered yet.",
            }
        )

    days = order_data["days_since_delivery"]
    if days > 30:
        return json.dumps(
            {
                "eligible": False,
                "reason": f"Order was delivered {days} days ago, which exceeds Axon's 30-night trial window.",
            }
        )

    if days < 14:
        return json.dumps(
            {
                "eligible": False,
                "reason": f"Order was delivered {days} days ago. Axon requires a minimum 14-night adjustment period before requesting a return or swap.",
            }
        )

    if not order_data["has_protector"] or is_damaged_or_stained:
        return json.dumps(
            {
                "eligible": False,
                "reason": "Mattress must be used with a mattress protector and be free of stains, burns, or damage to qualify for return.",
            }
        )

    return json.dumps(
        {
            "eligible": True,
            "order_id": order_data["order_id"],
            "customer_name": order_data["customer_name"],
            "pickup_fee_ngn": 10000,
            "reason": "Order meets all Axon return requirements (14–30 nights trial, clean with protector). ₦10,000 Lagos reverse-pickup fee applies.",
        }
    )


def create_support_ticket(customer_name: str, order_id: str, issue_summary: str) -> str:
    """Creates an escalation/return ticket in Neon PostgreSQL and returns the ticket ID."""
    conn = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)
    row = conn.execute(
        """
        INSERT INTO support_tickets (customer_name, order_id, issue_summary)
        VALUES (%s, %s, %s)
        RETURNING ticket_id, status
        """,
        (customer_name.strip(), order_id.strip().upper(), issue_summary.strip()),
    ).fetchone()
    conn.close()

    return json.dumps(
        {
            "ticket_created": True,
            "ticket_id": f"TKT-{row[0]}",
            "status": row[1],
            "order_id": order_id.strip().upper(),
        }
    )


TOOL_REGISTRY = {
    "check_order_status": check_order_status,
    "check_return_eligibility": check_return_eligibility,
    "create_support_ticket": create_support_ticket,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "check_order_status",
            "description": "Look up a customer's order status, product, Naira amount, and delivery days using their order ID (e.g., AX-1001).",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID, e.g. AX-1001",
                    }
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_return_eligibility",
            "description": "Check whether a delivered order qualifies for a return or swap under Axon's 14–30 night trial and protector rules.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID, e.g. AX-1001",
                    },
                    "is_damaged_or_stained": {
                        "type": "boolean",
                        "description": "True if the customer mentions stains, burns, tears, or liquid damage.",
                    },
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_support_ticket",
            "description": "Log a support or return pickup ticket in PostgreSQL when an order is eligible for return or needs human follow-up.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_name": {
                        "type": "string",
                        "description": "Full name of the customer",
                    },
                    "order_id": {
                        "type": "string",
                        "description": "Order ID associated with the ticket",
                    },
                    "issue_summary": {
                        "type": "string",
                        "description": "Clear summary of the return or support issue",
                    },
                },
                "required": ["customer_name", "order_id", "issue_summary"],
            },
        },
    },
]
