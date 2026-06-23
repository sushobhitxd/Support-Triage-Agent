"""
Terminal UI — interactive dashboard built with Textual.

Provides three panels:
1. Ticket Input: paste/type ticket JSON or chat messages
2. Agent Reasoning: live stream of the ReAct loop's thinking
3. Tool Execution Log: shows every tool call, policy check, and result

The operator can approve/reject high-risk tool calls via modal dialogs.
"""

from __future__ import annotations

import asyncio
import json

from rich.text import Text
from rich.panel import Panel
from rich.syntax import Syntax

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import (
    Header,
    Footer,
    TextArea,
    RichLog,
    Button,
    Static,
    Input,
)
from textual.screen import ModalScreen
from textual.binding import Binding

from .agent.orchestrator import Orchestrator, TriageResult
from .agent.reasoning import ReasoningStep


# ── Approval Modal ──

class ApprovalModal(ModalScreen[bool]):
    """Modal dialog for approving/rejecting high-risk tool calls."""

    def __init__(self, tool_name: str, args: dict, reason: str):
        super().__init__()
        self.tool_name = tool_name
        self.tool_args = args
        self.approval_reason = reason

    def compose(self) -> ComposeResult:
        args_str = json.dumps(self.tool_args, indent=2)
        yield Vertical(
            Static(f"🔐 APPROVAL REQUIRED", classes="modal-title"),
            Static(f"\n{self.approval_reason}\n", classes="modal-reason"),
            Static(f"Tool: [bold]{self.tool_name}[/bold]", classes="modal-detail"),
            Static(f"Arguments:\n{args_str}", classes="modal-detail"),
            Horizontal(
                Button("✅ Approve", id="approve", variant="success"),
                Button("❌ Reject", id="reject", variant="error"),
                classes="modal-buttons",
            ),
            classes="modal-container",
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "approve")


# ── Main Application ──

class TriageApp(App):
    """Terminal-based Support Triage Agent dashboard."""

    CSS = """
    Screen {
        layout: grid;
        grid-size: 2 2;
        grid-rows: 1fr 2fr;
        grid-gutter: 1;
    }

    #input-panel {
        row-span: 1;
        column-span: 2;
        border: solid $accent;
        padding: 1;
    }

    #reasoning-panel {
        border: solid $success;
        padding: 1;
    }

    #tools-panel {
        border: solid $warning;
        padding: 1;
    }

    .panel-title {
        text-style: bold;
        color: $text;
        padding: 0 1;
    }

    .modal-container {
        width: 70;
        height: auto;
        border: thick $error;
        background: $surface;
        padding: 2;
        margin: 4 8;
    }

    .modal-title {
        text-align: center;
        text-style: bold;
        color: $error;
        padding: 1;
    }

    .modal-reason {
        color: $warning;
        padding: 0 1;
    }

    .modal-detail {
        padding: 0 1;
    }

    .modal-buttons {
        height: 3;
        align: center middle;
        padding: 1;
    }

    Button {
        margin: 0 2;
    }

    #ticket-input {
        height: 5;
    }

    #submit-btn {
        dock: right;
        width: 16;
        margin: 0 1;
    }

    #status-bar {
        dock: bottom;
        height: 1;
        background: $accent;
        color: $text;
        padding: 0 2;
    }

    .input-row {
        height: auto;
        layout: horizontal;
    }
    """

    BINDINGS = [
        Binding("ctrl+s", "submit_ticket", "Submit Ticket"),
        Binding("ctrl+c", "quit", "Quit"),
        Binding("ctrl+l", "clear_logs", "Clear Logs"),
    ]

    TITLE = "Support Triage Agent"
    SUB_TITLE = "ReAct-powered ticket resolution"

    def __init__(self):
        super().__init__()
        self.orchestrator = Orchestrator()
        self._processing = False

    def compose(self) -> ComposeResult:
        yield Header()

        # Input panel (top, full width)
        with Vertical(id="input-panel"):
            yield Static("📋 Ticket Input (paste JSON or type a message, then Ctrl+S)", classes="panel-title")
            with Horizontal(classes="input-row"):
                yield TextArea(id="ticket-input")
                yield Button("Submit", id="submit-btn", variant="primary")

        # Reasoning panel (bottom left)
        with Vertical(id="reasoning-panel"):
            yield Static("🧠 Agent Reasoning", classes="panel-title")
            yield RichLog(id="reasoning-log", highlight=True, markup=True, wrap=True)

        # Tools panel (bottom right)
        with Vertical(id="tools-panel"):
            yield Static("🔧 Tool Execution Log", classes="panel-title")
            yield RichLog(id="tools-log", highlight=True, markup=True, wrap=True)

        yield Footer()

    async def on_mount(self) -> None:
        """Initialize the orchestrator when the app starts."""
        await self.orchestrator.initialize()
        self.orchestrator.approval_callback = self._handle_approval
        self._log_reasoning("[bold green]✅ Agent initialized and ready.[/bold green]")
        self._log_reasoning("Paste a ticket (JSON or plain text) and press Ctrl+S or click Submit.")

    async def on_unmount(self) -> None:
        """Clean up on exit."""
        await self.orchestrator.shutdown()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit-btn":
            self.action_submit_ticket()

    def action_submit_ticket(self) -> None:
        """Handle ticket submission."""
        if self._processing:
            self._log_reasoning("[yellow]⏳ Already processing a ticket. Please wait.[/yellow]")
            return

        text_area = self.query_one("#ticket-input", TextArea)
        raw_input = text_area.text.strip()

        if not raw_input:
            self._log_reasoning("[red]❌ No input provided.[/red]")
            return

        # Clear input and start processing
        text_area.clear()
        self._processing = True
        asyncio.create_task(self._process_ticket(raw_input))

    async def _process_ticket(self, raw_input: str) -> None:
        """Process a ticket asynchronously."""
        self._log_reasoning("\n" + "─" * 50)
        self._log_reasoning("[bold cyan]📨 New ticket received. Processing...[/bold cyan]")

        try:
            # Try to parse as JSON, otherwise treat as plain text
            try:
                parsed = json.loads(raw_input)
            except json.JSONDecodeError:
                parsed = raw_input

            result = await self.orchestrator.process_ticket(parsed)
            self._display_result(result)

        except Exception as e:
            self._log_reasoning(f"[bold red]💥 Error: {e}[/bold red]")
        finally:
            self._processing = False

    def _display_result(self, result: TriageResult) -> None:
        """Display the triage result in the UI panels."""
        # Safety flags
        if result.safety_flags:
            for flag in result.safety_flags:
                self._log_reasoning(f"[bold red]🚨 {flag}[/bold red]")

        # Routing info
        if result.product_name:
            self._log_reasoning(f"[bold blue]📦 Routed to: {result.product_name}[/bold blue]")

        # Reasoning steps
        if result.reasoning:
            for step in result.reasoning.steps:
                self._display_step(step)

        # Final response
        self._log_reasoning("\n[bold green]💬 Final Response to Customer:[/bold green]")
        self._log_reasoning(result.final_response)

        # Status
        status = "✅ Resolved" if result.success else f"❌ Failed: {result.error}"
        self._log_reasoning(f"\n[bold]{status}[/bold]")
        self._log_reasoning(f"Ticket: {result.ticket_id} | Session: {result.session_id}")

    def _display_step(self, step: ReasoningStep) -> None:
        """Display a single reasoning step."""
        self._log_reasoning(f"\n[dim]── Step {step.step_number} ──[/dim]")
        self._log_reasoning(f"[italic]💭 {step.thought}[/italic]")

        if step.action == "respond":
            self._log_reasoning("[green]→ Responding to customer[/green]")
        else:
            self._log_tools(f"[bold]🔧 {step.action}[/bold]({json.dumps(step.action_input)})")
            if step.observation:
                self._log_tools(step.observation)

    async def _handle_approval(self, tool_name: str, args: dict, reason: str) -> bool:
        """Show approval modal and wait for operator decision."""
        return await self.push_screen_wait(ApprovalModal(tool_name, args, reason))

    def _log_reasoning(self, message: str) -> None:
        """Write to the reasoning panel."""
        log = self.query_one("#reasoning-log", RichLog)
        log.write(message)

    def _log_tools(self, message: str) -> None:
        """Write to the tools panel."""
        log = self.query_one("#tools-log", RichLog)
        log.write(message)

    def action_clear_logs(self) -> None:
        """Clear both log panels."""
        self.query_one("#reasoning-log", RichLog).clear()
        self.query_one("#tools-log", RichLog).clear()
