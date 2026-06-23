"""
Tool core — policy engine, execution, and validation.

This is the critical safety boundary between the LLM and actual tool execution.
The LLM proposes tool calls; this module validates and executes them.
"""

from __future__ import annotations

import asyncio
import json
import yaml
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .implementations import TOOL_REGISTRY, TOOL_DEFINITIONS


def _load_products() -> dict:
    """Load product configs from config/products.yaml."""
    config_path = Path(__file__).parent.parent.parent / "config" / "products.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f).get("products", {})


@dataclass
class ToolCallRequest:
    """A validated tool call request."""
    name: str
    arguments: dict[str, Any]


@dataclass
class ToolCallResult:
    """Result of executing a tool call."""
    name: str
    success: bool
    result: dict[str, Any]
    error: str | None = None

    def to_summary(self) -> str:
        """Human-readable summary for audit logs and UI display."""
        if self.success:
            return f"✅ {self.name} → {json.dumps(self.result, indent=2)}"
        else:
            return f"❌ {self.name} failed: {self.error}"


class PolicyViolation(Exception):
    """Raised when a tool call violates the product's policy graph."""
    pass


class ToolExecutor:
    """
    Validates tool calls against the product policy graph and executes them.

    This is the critical safety boundary:
    - The LLM proposes which tools to call
    - The PolicyEngine checks if the call is allowed
    - Only then does the Executor run the actual function

    Usage:
        executor = ToolExecutor(product_id="cloudsync_pro")
        result = await executor.execute("verify_identity", {"customer_id": "C123", "email": "..."})
    """

    def __init__(self, product_id: str):
        self.product_id = product_id
        self._products = _load_products()
        self._product_config = self._products.get(product_id, {})
        self._tool_policies = self._product_config.get("tool_policies", {})
        self._available_tools = self._product_config.get("available_tools", [])
        self._approval_rules = self._product_config.get("approval_rules", {})

        # Track which tools have been successfully called in this session
        self.completed_tools: list[str] = []

    def get_available_tool_definitions(self) -> list[dict]:
        """
        Get OpenAI-format tool definitions for only the tools
        available to this product. Fed to the LLM.
        """
        return [
            TOOL_DEFINITIONS[name]
            for name in self._available_tools
            if name in TOOL_DEFINITIONS
        ]

    def get_available_tool_names(self) -> list[str]:
        """Get the list of tool names available for this product."""
        return list(self._available_tools)

    def check_policy(self, tool_name: str) -> tuple[bool, str]:
        """
        Check if a tool call is allowed under the current policy state.

        Returns:
            (is_allowed, reason) — reason explains why it was denied if not allowed.
        """
        # Check if tool exists for this product
        if tool_name not in self._available_tools:
            return False, f"Tool '{tool_name}' is not available for product '{self.product_id}'."

        # Check prerequisites
        prerequisites = self._tool_policies.get(tool_name, [])
        missing = [p for p in prerequisites if p not in self.completed_tools]

        if missing:
            missing_str = ", ".join(missing)
            return False, (
                f"Policy violation: '{tool_name}' requires [{missing_str}] to be completed first. "
                f"Completed so far: {self.completed_tools or 'none'}."
            )

        return True, "Allowed."

    def needs_approval(self, tool_name: str, arguments: dict) -> tuple[bool, str]:
        """
        Check if a tool call requires human operator approval.

        Returns:
            (needs_approval, reason)
        """
        # Refund approval check
        if tool_name == "issue_refund":
            amount = arguments.get("amount", 0)
            threshold = self._approval_rules.get("refund_auto_approve_max", 50.0)
            if amount > threshold:
                return True, f"Refund of ${amount:.2f} exceeds auto-approve threshold of ${threshold:.2f}."

        # Credit approval check
        if tool_name == "apply_credit":
            amount = arguments.get("amount", 0)
            threshold = self._approval_rules.get("credit_auto_approve_max", 25.0)
            if amount > threshold:
                return True, f"Credit of ${amount:.2f} exceeds auto-approve threshold of ${threshold:.2f}."

        return False, ""

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        skip_policy_check: bool = False,
    ) -> ToolCallResult:
        """
        Validate and execute a tool call.

        Steps:
        1. Check if the tool exists in the registry
        2. Validate against the product's policy graph
        3. Execute the tool function with timeout
        4. Record the tool as completed if successful

        Args:
            tool_name: Name of the tool to call.
            arguments: Keyword arguments for the tool function.
            skip_policy_check: If True, bypass policy validation (for testing).

        Returns:
            ToolCallResult with success status and result/error.
        """
        # Step 1: Check tool exists
        if tool_name not in TOOL_REGISTRY:
            return ToolCallResult(
                name=tool_name,
                success=False,
                result={},
                error=f"Unknown tool: '{tool_name}'",
            )

        # Step 2: Policy check
        if not skip_policy_check:
            allowed, reason = self.check_policy(tool_name)
            if not allowed:
                return ToolCallResult(
                    name=tool_name,
                    success=False,
                    result={},
                    error=reason,
                )

        # Step 3: Execute with timeout
        tool_fn = TOOL_REGISTRY[tool_name]
        try:
            result = await asyncio.wait_for(
                tool_fn(**arguments),
                timeout=10.0,  # 10-second timeout for tool execution
            )
        except asyncio.TimeoutError:
            return ToolCallResult(
                name=tool_name,
                success=False,
                result={},
                error=f"Tool '{tool_name}' timed out after 10 seconds.",
            )
        except TypeError as e:
            return ToolCallResult(
                name=tool_name,
                success=False,
                result={},
                error=f"Invalid arguments for '{tool_name}': {e}",
            )
        except Exception as e:
            return ToolCallResult(
                name=tool_name,
                success=False,
                result={},
                error=f"Tool '{tool_name}' raised an error: {e}",
            )

        # Step 4: Record completion if the tool itself reports success
        tool_success = result.get("success", False)
        if tool_success and tool_name not in self.completed_tools:
            self.completed_tools.append(tool_name)

        return ToolCallResult(
            name=tool_name,
            success=tool_success,
            result=result,
            error=result.get("error"),
        )
