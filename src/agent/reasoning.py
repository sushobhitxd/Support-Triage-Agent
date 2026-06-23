"""
Agent Reasoning — implements the ReAct (Reasoning + Acting) loop.

This is the "brain" of the agent. It:
1. Thinks about what to do next (using the LLM)
2. Decides whether to call a tool or respond to the customer
3. Observes the result
4. Repeats until the issue is resolved or max steps reached
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from ..llm import LLMClient
from ..rag.retriever import Retriever
from ..tools.core import ToolExecutor, ToolCallResult
from ..safety import CanaryManager


@dataclass
class ReasoningStep:
    """A single step in the ReAct loop — for audit logging and UI display."""
    step_number: int
    thought: str
    action: str          # tool name or "respond"
    action_input: Any    # tool args dict or response string
    observation: str     # tool result or empty for final response
    is_final: bool = False


@dataclass
class ReasoningResult:
    """Complete result of the reasoning process."""
    steps: list[ReasoningStep] = field(default_factory=list)
    final_response: str = ""
    tools_called: list[str] = field(default_factory=list)
    success: bool = True
    error: str | None = None


class ReActEngine:
    """
    Implements the ReAct loop for resolving support tickets.

    Flow per iteration:
    1. Build prompt with: system prompt + conversation + retrieved docs + tool state
    2. Ask LLM to think and decide next action (JSON output)
    3. If action is a tool call → validate policy → execute → feed result back
    4. If action is "respond" → return final customer response
    5. Repeat until resolved or max steps exceeded

    Args:
        llm: LLM client for generating responses.
        retriever: RAG retriever for fetching relevant docs.
        tool_executor: Tool executor with policy enforcement.
        canary: Canary token manager for injection detection.
        product_name: Display name of the current product.
        product_description: Description of the current product.
        max_steps: Maximum ReAct iterations before forcing a response.
    """

    def __init__(
        self,
        llm: LLMClient,
        retriever: Retriever,
        tool_executor: ToolExecutor,
        canary: CanaryManager,
        product_name: str,
        product_description: str,
        max_steps: int = 10,
        approval_callback=None,
    ):
        self.llm = llm
        self.retriever = retriever
        self.executor = tool_executor
        self.canary = canary
        self.product_name = product_name
        self.product_description = product_description
        self.max_steps = max_steps
        self.approval_callback = approval_callback  # async fn(tool_name, args, reason) -> bool

    async def run(
        self,
        conversation_text: str,
        customer_query: str,
    ) -> ReasoningResult:
        """
        Execute the full ReAct loop for a customer query.

        Args:
            conversation_text: Formatted conversation history.
            customer_query: The customer's latest message (used for RAG retrieval).

        Returns:
            ReasoningResult with all steps, final response, and tools called.
        """
        result = ReasoningResult()

        # Retrieve relevant documentation
        chunks = self.retriever.query(customer_query, self.executor.product_id)
        context = self.retriever.format_context(chunks)

        # Build the system message
        system_message = self.llm.build_system_message(
            product_name=self.product_name,
            product_description=self.product_description,
            canary_section=self.canary.get_prompt_section(),
        )

        # Conversation history for the LLM (accumulates tool results)
        messages = [
            {"role": "system", "content": system_message},
        ]

        for step_num in range(1, self.max_steps + 1):
            # Build the reasoning prompt for this step
            reasoning_prompt = self.llm.build_reasoning_prompt(
                product_name=self.product_name,
                available_tools=self.executor.get_available_tool_names(),
                completed_tools=self.executor.completed_tools,
                retrieved_context=context,
                conversation_history=conversation_text,
            )

            messages.append({"role": "user", "content": reasoning_prompt})

            # Ask the LLM to think and decide
            try:
                llm_response = await self.llm.complete(messages, temperature=0.1)
            except Exception as e:
                result.error = f"LLM call failed: {e}"
                result.success = False
                return result

            # Check canary token leakage
            if self.canary.check_output(llm_response):
                result.error = "🚨 CANARY TOKEN LEAKED — Prompt injection detected in LLM output!"
                result.success = False
                return result

            # Parse the LLM's JSON response
            parsed = self._parse_llm_response(llm_response)
            if parsed is None:
                # LLM didn't return valid JSON — treat as a direct response
                step = ReasoningStep(
                    step_number=step_num,
                    thought="(LLM returned non-JSON response)",
                    action="respond",
                    action_input=llm_response,
                    observation="",
                    is_final=True,
                )
                result.steps.append(step)
                result.final_response = llm_response
                return result

            thought = parsed.get("thought", "")
            action = parsed.get("action", "respond")
            action_input = parsed.get("action_input", "")

            # If action is "respond", we're done
            if action == "respond":
                step = ReasoningStep(
                    step_number=step_num,
                    thought=thought,
                    action="respond",
                    action_input=action_input,
                    observation="",
                    is_final=True,
                )
                result.steps.append(step)
                result.final_response = action_input if isinstance(action_input, str) else str(action_input)
                return result

            # Action is a tool call
            tool_args = action_input if isinstance(action_input, dict) else {}

            # Check if approval is needed
            needs_approval, approval_reason = self.executor.needs_approval(action, tool_args)
            if needs_approval and self.approval_callback:
                approved = await self.approval_callback(action, tool_args, approval_reason)
                if not approved:
                    observation = f"⚠️ Tool call '{action}' was REJECTED by the operator. Reason: {approval_reason}"
                    step = ReasoningStep(
                        step_number=step_num,
                        thought=thought,
                        action=action,
                        action_input=tool_args,
                        observation=observation,
                    )
                    result.steps.append(step)
                    messages.append({"role": "assistant", "content": llm_response})
                    messages.append({"role": "user", "content": f"Tool result: {observation}"})
                    continue

            # Execute the tool
            tool_result = await self.executor.execute(action, tool_args)

            observation = tool_result.to_summary()
            step = ReasoningStep(
                step_number=step_num,
                thought=thought,
                action=action,
                action_input=tool_args,
                observation=observation,
            )
            result.steps.append(step)
            result.tools_called.append(action)

            # Feed the result back into the conversation
            messages.append({"role": "assistant", "content": llm_response})
            messages.append({"role": "user", "content": f"Tool result for {action}: {json.dumps(tool_result.result, indent=2)}"})

            # Update conversation text with tool result for next iteration's context
            conversation_text += f"\n[TOOL_RESULT]: {action} → {json.dumps(tool_result.result)}"

        # Max steps exceeded — force a response
        result.final_response = (
            "I apologize, but I've been unable to fully resolve your issue through our automated system. "
            "I'm escalating this to a human support agent who will be able to help you further. "
            "Please expect a response within 4 hours."
        )
        result.error = f"Max reasoning steps ({self.max_steps}) exceeded."
        return result

    def _parse_llm_response(self, response: str) -> dict | None:
        """
        Parse the LLM's JSON response. Handles various formats:
        - Clean JSON
        - JSON wrapped in markdown code blocks
        - JSON with trailing text
        """
        # Try direct JSON parse first
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # Try extracting JSON from markdown code blocks
        json_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Try finding JSON object in the response
        brace_match = re.search(r"\{.*\}", response, re.DOTALL)
        if brace_match:
            try:
                return json.loads(brace_match.group(0))
            except json.JSONDecodeError:
                pass

        return None
