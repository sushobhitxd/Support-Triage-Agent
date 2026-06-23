"""
LLM client — provider-agnostic wrapper around LiteLLM.

Centralizes all LLM calls so switching providers is a config change.
Handles prompt construction, token counting, retries, and error handling.
"""

from __future__ import annotations

import json
import os
import yaml
from pathlib import Path
from typing import Any

import litellm
from dotenv import load_dotenv

# Load .env for API keys
load_dotenv()

# Suppress LiteLLM's verbose logging
litellm.set_verbose = False


def _load_config() -> dict:
    """Load settings from config/settings.yaml."""
    config_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    if config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f) or {}
    return {}


def _load_prompts() -> dict:
    """Load prompt templates from config/prompts.yaml."""
    prompts_path = Path(__file__).parent.parent / "config" / "prompts.yaml"
    if prompts_path.exists():
        with open(prompts_path) as f:
            return yaml.safe_load(f) or {}
    return {}


class LLMClient:
    """
    Provider-agnostic LLM client.

    Uses LiteLLM under the hood, which supports OpenAI, Anthropic,
    Ollama, and 100+ other providers with a unified API.
    """

    def __init__(self, model: str | None = None, temperature: float | None = None):
        config = _load_config().get("llm", {})
        self.model = model or os.getenv("LLM_MODEL") or config.get("model", "gpt-4o")
        self.temperature = temperature if temperature is not None else config.get("temperature", 0.2)
        self.max_tokens = config.get("max_tokens", 2048)
        self._prompts = _load_prompts()

    def get_prompt_template(self, name: str) -> str:
        """Retrieve a prompt template by name from config/prompts.yaml."""
        template = self._prompts.get(name, "")
        if not template:
            raise ValueError(f"Prompt template '{name}' not found in config/prompts.yaml")
        return template

    async def complete(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """
        Send a chat completion request and return the response text.

        Args:
            messages: List of {"role": "...", "content": "..."} dicts.
            temperature: Override default temperature.
            max_tokens: Override default max tokens.

        Returns:
            The assistant's response text.
        """
        response = await litellm.acompletion(
            model=self.model,
            messages=messages,
            temperature=temperature or self.temperature,
            max_tokens=max_tokens or self.max_tokens,
        )
        return response.choices[0].message.content

    async def complete_with_tools(
        self,
        messages: list[dict[str, str]],
        tools: list[dict],
        temperature: float | None = None,
    ) -> dict:
        """
        Send a chat completion with tool/function calling enabled.

        Args:
            messages: Conversation messages.
            tools: List of tool definitions in OpenAI function-calling format.

        Returns:
            Dict with 'content' (text response) and 'tool_calls' (list of tool calls).
        """
        response = await litellm.acompletion(
            model=self.model,
            messages=messages,
            tools=tools,
            temperature=temperature or self.temperature,
            max_tokens=self.max_tokens,
        )
        choice = response.choices[0].message

        result = {
            "content": choice.content or "",
            "tool_calls": [],
        }

        if choice.tool_calls:
            for tc in choice.tool_calls:
                result["tool_calls"].append({
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": json.loads(tc.function.arguments),
                })

        return result

    async def classify(self, prompt: str) -> str:
        """
        Simple single-turn classification call.
        Returns the raw LLM response stripped of whitespace.
        """
        messages = [{"role": "user", "content": prompt}]
        response = await self.complete(messages, temperature=0.0)
        return response.strip()

    def build_system_message(
        self,
        product_name: str,
        product_description: str,
        canary_section: str = "",
    ) -> str:
        """
        Build the full system prompt by filling in the template.

        Combines the system_prompt + safety_prompt templates with
        product-specific info and the canary token section.
        """
        system = self.get_prompt_template("system_prompt").format(
            product_name=product_name,
            product_description=product_description,
            canary_section=canary_section,
        )
        safety = self.get_prompt_template("safety_prompt")
        return system + "\n\n" + safety

    def build_reasoning_prompt(
        self,
        product_name: str,
        available_tools: list[str],
        completed_tools: list[str],
        retrieved_context: str,
        conversation_history: str,
    ) -> str:
        """Build the reasoning prompt for the ReAct loop."""
        template = self.get_prompt_template("reasoning_prompt")
        return template.format(
            product_name=product_name,
            available_tools=", ".join(available_tools),
            completed_tools=", ".join(completed_tools) if completed_tools else "None yet",
            retrieved_context=retrieved_context,
            conversation_history=conversation_history,
        )
