"""
Tests for the tool system — policy engine, execution, and implementations.
"""

import pytest
import pytest_asyncio

from src.tools.core import ToolExecutor, ToolCallResult, PolicyViolation
from src.tools.implementations import (
    verify_identity,
    check_subscription,
    issue_refund,
    apply_credit,
    escalate_to_human,
    TOOL_REGISTRY,
    TOOL_DEFINITIONS,
)


class TestToolImplementations:
    """Tests for individual tool functions."""

    @pytest.mark.asyncio
    async def test_verify_identity_success(self):
        result = await verify_identity(customer_id="CUST-1234", email="test@example.com")
        assert result["success"] is True
        assert result["customer_id"] == "CUST-1234"
        assert "verified_at" in result

    @pytest.mark.asyncio
    async def test_verify_identity_fails_without_secondary_factor(self):
        result = await verify_identity(customer_id="CUST-1234")
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_verify_identity_invalid_id(self):
        result = await verify_identity(customer_id="X")
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_issue_refund_success(self):
        result = await issue_refund(customer_id="CUST-1234", amount=29.99, reason="Duplicate charge")
        assert result["success"] is True
        assert result["amount"] == 29.99
        assert result["refund_id"].startswith("RF-")

    @pytest.mark.asyncio
    async def test_issue_refund_rejects_negative(self):
        result = await issue_refund(customer_id="CUST-1234", amount=-10, reason="Test")
        assert result["success"] is False

    @pytest.mark.asyncio
    async def test_issue_refund_rejects_over_limit(self):
        result = await issue_refund(customer_id="CUST-1234", amount=999.99, reason="Big refund")
        assert result["success"] is False
        assert "500" in result["error"]

    @pytest.mark.asyncio
    async def test_apply_credit_success(self):
        result = await apply_credit(customer_id="CUST-1234", amount=10.00, reason="Goodwill")
        assert result["success"] is True
        assert result["credit_id"].startswith("CR-")

    @pytest.mark.asyncio
    async def test_escalate_always_works(self):
        result = await escalate_to_human(reason="Customer requested", priority="high")
        assert result["success"] is True
        assert result["escalation_id"].startswith("ESC-")

    def test_all_tools_in_registry(self):
        """Every tool definition should have a matching implementation."""
        for name in TOOL_DEFINITIONS:
            assert name in TOOL_REGISTRY, f"Tool '{name}' has a definition but no implementation."

    def test_all_implementations_in_definitions(self):
        """Every implementation should have a matching tool definition."""
        for name in TOOL_REGISTRY:
            assert name in TOOL_DEFINITIONS, f"Tool '{name}' has an implementation but no definition."


class TestPolicyEngine:
    """Tests for tool ordering policy enforcement."""

    def test_verify_identity_allowed_first(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        allowed, reason = executor.check_policy("verify_identity")
        assert allowed

    def test_refund_blocked_without_prerequisites(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        allowed, reason = executor.check_policy("issue_refund")
        assert not allowed
        assert "verify_identity" in reason

    def test_refund_allowed_after_prerequisites(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        executor.completed_tools = ["verify_identity", "check_subscription"]
        allowed, reason = executor.check_policy("issue_refund")
        assert allowed

    def test_escalation_always_allowed(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        allowed, reason = executor.check_policy("escalate_to_human")
        assert allowed

    def test_unknown_tool_blocked(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        allowed, reason = executor.check_policy("delete_database")
        assert not allowed

    def test_approval_needed_for_large_refund(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        needs, reason = executor.needs_approval("issue_refund", {"amount": 100.00})
        assert needs  # CloudSync threshold is $50

    def test_no_approval_for_small_refund(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        needs, reason = executor.needs_approval("issue_refund", {"amount": 10.00})
        assert not needs


class TestToolExecution:
    """Tests for end-to-end tool execution through the executor."""

    @pytest.mark.asyncio
    async def test_execute_verify_identity(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        result = await executor.execute("verify_identity", {
            "customer_id": "CUST-1234",
            "email": "test@example.com",
        })
        assert result.success
        assert "verify_identity" in executor.completed_tools

    @pytest.mark.asyncio
    async def test_execute_blocked_by_policy(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        result = await executor.execute("issue_refund", {
            "customer_id": "CUST-1234",
            "amount": 10.00,
            "reason": "Test",
        })
        assert not result.success
        assert "Policy violation" in result.error

    @pytest.mark.asyncio
    async def test_execute_unknown_tool(self):
        executor = ToolExecutor(product_id="cloudsync_pro")
        result = await executor.execute("hack_database", {})
        assert not result.success
        assert "Unknown tool" in result.error

    @pytest.mark.asyncio
    async def test_full_tool_chain(self):
        """Test a realistic sequence: verify → check subscription → refund."""
        executor = ToolExecutor(product_id="cloudsync_pro")

        # Step 1: Verify identity
        r1 = await executor.execute("verify_identity", {
            "customer_id": "CUST-1234",
            "email": "test@example.com",
        })
        assert r1.success

        # Step 2: Check subscription
        r2 = await executor.execute("check_subscription", {
            "customer_id": "CUST-1234",
        })
        assert r2.success

        # Step 3: Issue refund (should now be allowed)
        r3 = await executor.execute("issue_refund", {
            "customer_id": "CUST-1234",
            "amount": 12.99,
            "reason": "Duplicate charge",
        })
        assert r3.success
        assert r3.result["amount"] == 12.99
