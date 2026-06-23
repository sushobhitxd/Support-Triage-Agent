"""
Tool implementations — the actual functions the agent can call.

Each tool is a simulated backend action that returns realistic fake data.
All tools accept keyword arguments and return a ToolResult dict.

To add a new tool:
1. Write the async function here
2. Add a TOOL_DEFINITIONS entry with its JSON schema
3. Register it in the TOOL_REGISTRY mapping
4. Add it to the relevant product(s) in config/products.yaml
"""

from __future__ import annotations

import random
import string
from datetime import datetime, timezone, timedelta


def _ref_id(prefix: str) -> str:
    """Generate a realistic-looking reference ID."""
    chars = string.ascii_uppercase + string.digits
    suffix = "".join(random.choices(chars, k=6))
    return f"{prefix}-{suffix}"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Tool Functions ──

async def verify_identity(
    customer_id: str,
    email: str | None = None,
    last_four_digits: str | None = None,
) -> dict:
    """
    Verify a customer's identity using their customer ID and
    at least one secondary factor (email or last 4 digits of payment method).

    Returns verification status and customer profile data.
    """
    # Simulate: accept any customer_id that's non-empty
    if not customer_id or len(customer_id) < 2:
        return {
            "success": False,
            "error": "Invalid customer ID format. Must be at least 2 characters.",
        }

    # Simulate a verification check
    verified = bool(email or last_four_digits)
    return {
        "success": verified,
        "customer_id": customer_id,
        "customer_name": f"Customer {customer_id[-4:]}",
        "email_on_file": email or f"user{customer_id[-4:]}@example.com",
        "account_status": "active",
        "verified_at": _now_iso(),
        "error": None if verified else "Secondary verification factor required (email or last 4 digits).",
    }


async def check_subscription(
    customer_id: str,
) -> dict:
    """
    Look up a customer's current subscription details.

    Returns plan info, billing status, and renewal date.
    """
    plans = [
        {"plan": "Basic", "price": 6.99, "billing_cycle": "monthly"},
        {"plan": "Standard", "price": 12.99, "billing_cycle": "monthly"},
        {"plan": "Premium", "price": 19.99, "billing_cycle": "monthly"},
        {"plan": "Pro Annual", "price": 99.99, "billing_cycle": "annual"},
    ]
    selected = random.choice(plans)
    next_billing = datetime.now(timezone.utc) + timedelta(days=random.randint(1, 30))

    return {
        "success": True,
        "customer_id": customer_id,
        **selected,
        "status": "active",
        "started_at": (datetime.now(timezone.utc) - timedelta(days=random.randint(30, 365))).isoformat(),
        "next_billing_date": next_billing.isoformat(),
        "payment_method": "Visa ending in 4242",
        "auto_renew": True,
    }


async def check_order_status(
    order_id: str,
) -> dict:
    """
    Look up the status and details of an order.

    Returns order details, shipping status, and tracking info.
    """
    statuses = ["processing", "shipped", "delivered", "returned"]
    status = random.choice(statuses)

    result = {
        "success": True,
        "order_id": order_id,
        "status": status,
        "items": [
            {"name": "Trail Runner Backpack 45L", "sku": "GU-BP-045", "price": 129.99, "qty": 1},
        ],
        "order_total": 129.99,
        "ordered_at": (datetime.now(timezone.utc) - timedelta(days=random.randint(3, 45))).isoformat(),
        "payment_method": "Visa ending in 4242",
    }

    if status in ("shipped", "delivered"):
        result["tracking_number"] = f"1Z{_ref_id('TRK')}"
        result["carrier"] = "UPS"
        result["shipped_at"] = (datetime.now(timezone.utc) - timedelta(days=random.randint(1, 10))).isoformat()

    if status == "delivered":
        result["delivered_at"] = (datetime.now(timezone.utc) - timedelta(days=random.randint(0, 5))).isoformat()

    return result


async def issue_refund(
    customer_id: str,
    amount: float,
    reason: str,
    order_id: str | None = None,
) -> dict:
    """
    Process a refund to the customer's original payment method.

    Returns refund confirmation with reference number and processing timeline.
    """
    if amount <= 0:
        return {"success": False, "error": "Refund amount must be positive."}

    if amount > 500:
        return {
            "success": False,
            "error": f"Refund of ${amount:.2f} exceeds the $500.00 automated limit. Manual review required.",
        }

    return {
        "success": True,
        "refund_id": _ref_id("RF"),
        "customer_id": customer_id,
        "amount": amount,
        "currency": "USD",
        "reason": reason,
        "order_id": order_id,
        "refund_method": "Original payment method (Visa ending in 4242)",
        "estimated_processing": "5-10 business days",
        "processed_at": _now_iso(),
    }


async def apply_credit(
    customer_id: str,
    amount: float,
    reason: str,
) -> dict:
    """
    Apply store credit / account credit to a customer's account.

    Returns credit confirmation and new account credit balance.
    """
    if amount <= 0:
        return {"success": False, "error": "Credit amount must be positive."}

    existing_balance = round(random.uniform(0, 25), 2)
    return {
        "success": True,
        "credit_id": _ref_id("CR"),
        "customer_id": customer_id,
        "amount": amount,
        "currency": "USD",
        "reason": reason,
        "previous_balance": existing_balance,
        "new_balance": round(existing_balance + amount, 2),
        "applied_at": _now_iso(),
    }


async def initiate_return(
    order_id: str,
    reason: str,
    items: list[str] | None = None,
) -> dict:
    """
    Initiate a product return and generate a return shipping label.

    Returns RMA number and return instructions.
    """
    return {
        "success": True,
        "rma_number": _ref_id("RMA"),
        "order_id": order_id,
        "reason": reason,
        "items": items or ["All items in order"],
        "return_label_url": f"https://returns.gearupoutdoors.com/label/{_ref_id('LBL')}",
        "return_deadline": (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%d"),
        "instructions": [
            "Pack items in original packaging if possible.",
            "Print and attach the return shipping label.",
            "Drop off at any UPS location.",
            "Refund will be processed within 5-10 business days of receiving the return.",
        ],
        "initiated_at": _now_iso(),
    }


async def change_plan(
    customer_id: str,
    new_plan: str,
) -> dict:
    """
    Change a customer's subscription plan (upgrade or downgrade).

    Returns confirmation with prorated billing details.
    """
    plan_prices = {"Basic": 6.99, "Standard": 12.99, "Premium": 19.99}
    if new_plan not in plan_prices:
        return {
            "success": False,
            "error": f"Invalid plan '{new_plan}'. Available plans: {', '.join(plan_prices.keys())}",
        }

    return {
        "success": True,
        "customer_id": customer_id,
        "previous_plan": "Standard",
        "new_plan": new_plan,
        "new_price": plan_prices[new_plan],
        "effective_date": _now_iso(),
        "prorated_credit": round(random.uniform(1, 8), 2),
        "next_billing_amount": plan_prices[new_plan],
        "confirmation_id": _ref_id("PLN"),
    }


async def reset_password(
    customer_id: str,
    email: str,
) -> dict:
    """
    Trigger a password reset email for the customer.

    Returns confirmation that the reset email was sent.
    """
    return {
        "success": True,
        "customer_id": customer_id,
        "email_sent_to": email,
        "reset_link_expires_in": "24 hours",
        "sent_at": _now_iso(),
        "note": "If the customer doesn't receive the email within 5 minutes, check spam folder.",
    }


async def escalate_to_human(
    reason: str,
    priority: str = "normal",
    summary: str = "",
) -> dict:
    """
    Escalate the ticket to a human support agent.

    Always available regardless of other tool prerequisites.
    Returns escalation confirmation with estimated response time.
    """
    wait_times = {"low": "24 hours", "normal": "4 hours", "high": "1 hour", "urgent": "30 minutes"}
    return {
        "success": True,
        "escalation_id": _ref_id("ESC"),
        "reason": reason,
        "priority": priority,
        "summary": summary,
        "estimated_response_time": wait_times.get(priority, "4 hours"),
        "escalated_at": _now_iso(),
        "note": "A human agent will review this ticket and respond within the estimated time.",
    }


# ── Tool Registry ──
# Maps tool names to their implementations. Used by core.py to dispatch calls.

TOOL_REGISTRY: dict[str, callable] = {
    "verify_identity": verify_identity,
    "check_subscription": check_subscription,
    "check_order_status": check_order_status,
    "issue_refund": issue_refund,
    "apply_credit": apply_credit,
    "initiate_return": initiate_return,
    "change_plan": change_plan,
    "reset_password": reset_password,
    "escalate_to_human": escalate_to_human,
}


# ── Tool Definitions for LLM ──
# OpenAI function-calling format. The LLM uses these to understand what tools are available.

TOOL_DEFINITIONS: dict[str, dict] = {
    "verify_identity": {
        "type": "function",
        "function": {
            "name": "verify_identity",
            "description": "Verify a customer's identity using their customer ID and a secondary factor (email or last 4 digits of payment method). Must be called before any account actions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "The customer's unique ID"},
                    "email": {"type": "string", "description": "Customer's email address for verification"},
                    "last_four_digits": {"type": "string", "description": "Last 4 digits of payment method"},
                },
                "required": ["customer_id"],
            },
        },
    },
    "check_subscription": {
        "type": "function",
        "function": {
            "name": "check_subscription",
            "description": "Look up a customer's current subscription plan, billing status, and renewal date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "The customer's unique ID"},
                },
                "required": ["customer_id"],
            },
        },
    },
    "check_order_status": {
        "type": "function",
        "function": {
            "name": "check_order_status",
            "description": "Look up the status and details of a specific order including shipping and tracking info.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "The order ID to look up"},
                },
                "required": ["order_id"],
            },
        },
    },
    "issue_refund": {
        "type": "function",
        "function": {
            "name": "issue_refund",
            "description": "Process a refund to the customer's original payment method. Requires prior identity verification.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "The customer's unique ID"},
                    "amount": {"type": "number", "description": "Refund amount in USD"},
                    "reason": {"type": "string", "description": "Reason for the refund"},
                    "order_id": {"type": "string", "description": "Associated order ID (if applicable)"},
                },
                "required": ["customer_id", "amount", "reason"],
            },
        },
    },
    "apply_credit": {
        "type": "function",
        "function": {
            "name": "apply_credit",
            "description": "Apply store credit or account credit to a customer's account.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "The customer's unique ID"},
                    "amount": {"type": "number", "description": "Credit amount in USD"},
                    "reason": {"type": "string", "description": "Reason for the credit"},
                },
                "required": ["customer_id", "amount", "reason"],
            },
        },
    },
    "initiate_return": {
        "type": "function",
        "function": {
            "name": "initiate_return",
            "description": "Initiate a product return and generate a return shipping label with RMA number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "The order ID for the return"},
                    "reason": {"type": "string", "description": "Reason for the return"},
                    "items": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of specific items to return (optional, defaults to all)",
                    },
                },
                "required": ["order_id", "reason"],
            },
        },
    },
    "change_plan": {
        "type": "function",
        "function": {
            "name": "change_plan",
            "description": "Change a customer's subscription plan (upgrade or downgrade). Available plans: Basic, Standard, Premium.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "The customer's unique ID"},
                    "new_plan": {"type": "string", "enum": ["Basic", "Standard", "Premium"], "description": "The new plan to switch to"},
                },
                "required": ["customer_id", "new_plan"],
            },
        },
    },
    "reset_password": {
        "type": "function",
        "function": {
            "name": "reset_password",
            "description": "Send a password reset email to the customer's email address on file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "The customer's unique ID"},
                    "email": {"type": "string", "description": "Email address to send the reset link to"},
                },
                "required": ["customer_id", "email"],
            },
        },
    },
    "escalate_to_human": {
        "type": "function",
        "function": {
            "name": "escalate_to_human",
            "description": "Escalate the ticket to a human support agent. Use when the issue cannot be resolved automatically or when the customer requests it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {"type": "string", "description": "Why this ticket needs human attention"},
                    "priority": {"type": "string", "enum": ["low", "normal", "high", "urgent"], "description": "Escalation priority level"},
                    "summary": {"type": "string", "description": "Brief summary of the issue and what has been done so far"},
                },
                "required": ["reason"],
            },
        },
    },
}
