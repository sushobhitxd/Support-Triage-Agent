"""
Tests for conversation parsing and context management.
"""

import pytest
import json

from src.conversation import (
    Conversation,
    Turn,
    Role,
    parse_ticket_json,
)


class TestConversationParsing:
    """Tests for parsing various ticket formats."""

    def test_parse_json_message_list(self):
        raw = [
            {"role": "customer", "content": "I need help"},
            {"role": "agent", "content": "How can I help?"},
        ]
        convo = parse_ticket_json(raw)
        assert len(convo.turns) == 2
        assert convo.turns[0].role == Role.CUSTOMER
        assert convo.turns[1].role == Role.AGENT

    def test_parse_json_string(self):
        raw = json.dumps([
            {"role": "customer", "content": "Hello"},
        ])
        convo = parse_ticket_json(raw)
        assert len(convo.turns) == 1

    def test_parse_dict_with_messages(self):
        raw = {
            "ticket_id": "TKT-001",
            "customer_id": "CUST-123",
            "messages": [
                {"role": "customer", "content": "Help me"},
            ],
        }
        convo = parse_ticket_json(raw)
        assert convo.ticket_id == "TKT-001"
        assert convo.customer_id == "CUST-123"
        assert len(convo.turns) == 1

    def test_parse_plain_text(self):
        convo = parse_ticket_json("I need a refund for my order.")
        assert len(convo.turns) == 1
        assert convo.turns[0].role == Role.CUSTOMER

    def test_role_normalization(self):
        raw = [
            {"role": "user", "content": "msg1"},
            {"role": "support", "content": "msg2"},
            {"role": "bot", "content": "msg3"},
            {"role": "representative", "content": "msg4"},
        ]
        convo = parse_ticket_json(raw)
        assert convo.turns[0].role == Role.CUSTOMER
        assert convo.turns[1].role == Role.AGENT
        assert convo.turns[2].role == Role.AGENT
        assert convo.turns[3].role == Role.AGENT

    def test_parse_dict_with_conversation_key(self):
        raw = {
            "conversation": [
                {"role": "customer", "content": "Hello"},
            ]
        }
        convo = parse_ticket_json(raw)
        assert len(convo.turns) == 1

    def test_parse_dict_with_single_message(self):
        raw = {"message": "I need help with billing."}
        convo = parse_ticket_json(raw)
        assert len(convo.turns) == 1


class TestConversationManagement:
    """Tests for conversation context window management."""

    def test_format_short_conversation(self):
        convo = Conversation()
        convo.add_turn(Role.CUSTOMER, "Hello")
        convo.add_turn(Role.AGENT, "How can I help?")

        formatted = convo.format_for_llm()
        assert "[CUSTOMER]: Hello" in formatted
        assert "[AGENT]: How can I help?" in formatted

    def test_format_long_conversation_truncates(self):
        convo = Conversation()
        for i in range(30):
            convo.add_turn(Role.CUSTOMER, f"Message {i}")

        formatted = convo.format_for_llm(max_turns=10)
        assert "omitted" in formatted
        assert "Message 29" in formatted  # Latest message should be there
        assert "Message 0" not in formatted  # Oldest should be dropped

    def test_get_latest_customer_message(self):
        convo = Conversation()
        convo.add_turn(Role.CUSTOMER, "First question")
        convo.add_turn(Role.AGENT, "Response")
        convo.add_turn(Role.CUSTOMER, "Follow-up question")

        assert convo.get_latest_customer_message() == "Follow-up question"

    def test_get_customer_messages(self):
        convo = Conversation()
        convo.add_turn(Role.CUSTOMER, "Q1")
        convo.add_turn(Role.AGENT, "A1")
        convo.add_turn(Role.CUSTOMER, "Q2")

        msgs = convo.get_customer_messages()
        assert msgs == ["Q1", "Q2"]

    def test_to_dict_roundtrip(self):
        convo = Conversation()
        convo.add_turn(Role.CUSTOMER, "Hello")
        dicts = convo.to_dict_list()

        assert dicts[0]["role"] == "customer"
        assert dicts[0]["content"] == "Hello"

        # Roundtrip through Turn.from_dict
        turn = Turn.from_dict(dicts[0])
        assert turn.role == Role.CUSTOMER
        assert turn.content == "Hello"
