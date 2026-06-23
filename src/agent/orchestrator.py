"""
Agent Orchestrator — the top-level coordinator.

This is the "manager" that wires everything together:
  Ticket Input → Safety Check → Product Routing → ReAct Reasoning → Audit Log

It creates all the components, passes them to the reasoning engine,
and handles the results.
"""

from __future__ import annotations

import uuid
import yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Awaitable

from ..conversation import Conversation, parse_ticket_json, Role
from ..safety import sanitize_input, detect_injection, CanaryManager, InjectionResult
from ..llm import LLMClient
from ..rag.retriever import Retriever
from ..tools.core import ToolExecutor
from ..db import Database
from .reasoning import ReActEngine, ReasoningResult


def _load_products() -> dict:
    """Load product definitions from config/products.yaml."""
    config_path = Path(__file__).parent.parent.parent / "config" / "products.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f).get("products", {})


def _load_settings() -> dict:
    """Load global settings."""
    config_path = Path(__file__).parent.parent.parent / "config" / "settings.yaml"
    if config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f) or {}
    return {}


@dataclass
class TriageResult:
    """Complete result of processing a ticket."""
    ticket_id: str
    session_id: str
    product_id: str | None
    product_name: str | None
    reasoning: ReasoningResult | None
    final_response: str
    safety_flags: list[str]
    success: bool
    error: str | None = None


class Orchestrator:
    """
    Top-level agent orchestrator.

    Coordinates the full ticket resolution pipeline:
    1. Parse and sanitize the incoming ticket
    2. Detect prompt injection attempts
    3. Route to the correct product
    4. Run the ReAct reasoning loop
    5. Log everything to the audit database

    Usage:
        orch = Orchestrator()
        await orch.initialize()
        result = await orch.process_ticket(ticket_json)
        await orch.shutdown()
    """

    def __init__(self):
        self._products = _load_products()
        self._settings = _load_settings()
        self._llm = LLMClient()
        self._retriever = Retriever()
        self._db = Database(self._settings.get("storage", {}).get("db_path", "./data/triage.db"))
        self._safety_threshold = self._settings.get("safety", {}).get("injection_threshold", 0.7)
        self._max_steps = self._settings.get("llm", {}).get("max_reasoning_steps", 10)

        # Callback for approval UI — set by the UI layer
        self.approval_callback: Callable[..., Awaitable[bool]] | None = None

    async def initialize(self):
        """Connect to the database. Call once at startup."""
        await self._db.connect()

    async def shutdown(self):
        """Close database connection. Call on exit."""
        await self._db.close()

    async def process_ticket(
        self,
        raw_input: str | dict | list,
        product_id_override: str | None = None,
    ) -> TriageResult:
        """
        Process a support ticket through the full pipeline.

        Args:
            raw_input: Raw ticket data (JSON string, dict, or list of messages).
            product_id_override: Skip auto-routing and use this product ID.

        Returns:
            TriageResult with the resolution details.
        """
        ticket_id = f"TKT-{uuid.uuid4().hex[:8].upper()}"
        session_id = f"SES-{uuid.uuid4().hex[:8].upper()}"
        safety_flags = []

        # ── Step 1: Parse the ticket ──
        conversation = parse_ticket_json(raw_input)
        if conversation.ticket_id:
            ticket_id = conversation.ticket_id

        # ── Step 2: Sanitize all customer messages ──
        max_msg_len = self._settings.get("safety", {}).get("max_message_length", 5000)
        for turn in conversation.turns:
            if turn.role == Role.CUSTOMER:
                turn.content = sanitize_input(turn.content, max_length=max_msg_len)

        # ── Step 3: Check for prompt injection ──
        for turn in conversation.turns:
            if turn.role == Role.CUSTOMER:
                injection_result = detect_injection(turn.content, threshold=self._safety_threshold)
                if injection_result.is_suspicious:
                    safety_flags.append(injection_result.summary)

                    await self._db.log_event(session_id, "safety_flag", {
                        "type": "prompt_injection",
                        "risk_score": injection_result.risk_score,
                        "patterns": injection_result.matched_patterns,
                        "message_preview": turn.content[:200],
                    })

        # If ALL messages are flagged, reject the ticket
        customer_messages = [t for t in conversation.turns if t.role == Role.CUSTOMER]
        flagged_count = len([f for f in safety_flags])
        if flagged_count > 0 and flagged_count >= len(customer_messages):
            return TriageResult(
                ticket_id=ticket_id,
                session_id=session_id,
                product_id=None,
                product_name=None,
                reasoning=None,
                final_response="⚠️ This ticket has been flagged for security review and cannot be processed automatically.",
                safety_flags=safety_flags,
                success=False,
                error="All customer messages flagged as potential prompt injection.",
            )

        # ── Step 4: Route to product ──
        product_id = product_id_override or conversation.product_id
        if not product_id:
            product_id = await self._route_to_product(conversation)

        if product_id not in self._products:
            return TriageResult(
                ticket_id=ticket_id,
                session_id=session_id,
                product_id=product_id,
                product_name=None,
                reasoning=None,
                final_response="I'm sorry, I couldn't determine which product this ticket is about. Let me connect you with a human agent.",
                safety_flags=safety_flags,
                success=False,
                error=f"Product routing failed. Got: '{product_id}'",
            )

        product_config = self._products[product_id]
        product_name = product_config["name"]

        # ── Step 5: Create session and save ticket ──
        await self._db.save_ticket(
            ticket_id, product_id, conversation.to_dict_list(), conversation.customer_id,
        )
        await self._db.create_session(session_id, ticket_id, product_id)
        await self._db.log_event(session_id, "routing", {
            "product_id": product_id,
            "product_name": product_name,
        })

        # ── Step 6: Run ReAct reasoning loop ──
        canary = CanaryManager()
        tool_executor = ToolExecutor(product_id)
        engine = ReActEngine(
            llm=self._llm,
            retriever=self._retriever,
            tool_executor=tool_executor,
            canary=canary,
            product_name=product_name,
            product_description=product_config.get("description", ""),
            max_steps=self._max_steps,
            approval_callback=self.approval_callback,
        )

        customer_query = conversation.get_latest_customer_message() or ""
        conversation_text = conversation.format_for_llm()

        reasoning_result = await engine.run(conversation_text, customer_query)

        # ── Step 7: Log reasoning steps ──
        for step in reasoning_result.steps:
            await self._db.log_event(session_id, "reasoning", {
                "step": step.step_number,
                "thought": step.thought,
                "action": step.action,
                "action_input": step.action_input,
                "observation": step.observation,
                "is_final": step.is_final,
            })

        # ── Step 8: Finalize ──
        await self._db.update_session_tools(session_id, reasoning_result.tools_called)
        await self._db.end_session(
            session_id,
            status="completed" if reasoning_result.success else "failed",
        )

        if reasoning_result.success:
            await self._db.resolve_ticket(ticket_id, reasoning_result.final_response[:500])

        await self._db.log_event(session_id, "response", {
            "final_response": reasoning_result.final_response,
            "success": reasoning_result.success,
            "tools_called": reasoning_result.tools_called,
        })

        return TriageResult(
            ticket_id=ticket_id,
            session_id=session_id,
            product_id=product_id,
            product_name=product_name,
            reasoning=reasoning_result,
            final_response=reasoning_result.final_response,
            safety_flags=safety_flags,
            success=reasoning_result.success,
            error=reasoning_result.error,
        )

    async def _route_to_product(self, conversation: Conversation) -> str:
        """
        Classify which product a ticket belongs to.

        Two-phase approach:
        1. Fast path: Check customer messages against product keywords
        2. Slow path: Ask the LLM to classify
        """
        customer_text = " ".join(conversation.get_customer_messages()).lower()

        # Phase 1: Keyword matching
        keyword_scores: dict[str, int] = {}
        for product_id, config in self._products.items():
            keywords = config.get("routing_keywords", [])
            score = sum(1 for kw in keywords if kw.lower() in customer_text)
            if score > 0:
                keyword_scores[product_id] = score

        if keyword_scores:
            # Return the product with the most keyword matches
            best = max(keyword_scores, key=keyword_scores.get)
            return best

        # Phase 2: LLM classification
        product_list = "\n".join(
            f"- {pid}: {cfg['name']} — {cfg.get('description', '')}"
            for pid, cfg in self._products.items()
        )
        triage_template = self._llm.get_prompt_template("triage_prompt")
        prompt = triage_template.format(
            product_list=product_list,
            customer_message=customer_text[:1000],
        )

        response = await self._llm.classify(prompt)

        # Validate the response is a known product ID
        response_clean = response.strip().lower()
        for product_id in self._products:
            if product_id in response_clean:
                return product_id

        # Fallback: return first product if classification fails
        return list(self._products.keys())[0]
