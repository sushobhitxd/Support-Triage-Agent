# Support Triage Agent

A terminal-based AI agent that reads support documentation, parses multi-turn customer conversations, defends against adversarial prompt injections, and autonomously executes internal tool calls to resolve support tickets across three products.

## Products

| Product | Type | Description |
|---------|------|-------------|
| **CloudSync Pro** | SaaS | Cloud storage & file synchronization platform |
| **GearUp Outdoors** | E-commerce | Online outdoor & sports equipment store |
| **StreamLine Plus** | Subscription | Video streaming service with tiered plans |

---

## Technical Architecture & Workflow

Here is how a support ticket travels through the system from initial ingest to the final resolution:

![alt text](image.png)


### Why We Made These Architectural Choices

1. **Deterministic Safety Boundary**: Instead of relying on the LLM to follow instructions and not run unauthorized actions (like issuing refunds to unverified users), we built a separate **Python-based Policy Engine**. Every tool call is intercepted and validated. If it violates sequence rules (e.g. refund before identity verification), the Policy Engine blocks it and returns a policy error observation to the LLM.
2. **Local RAG (Vector Database)**: Rather than querying cloud-based embedding APIs (which introduce cost and network latency), we integrated **ChromaDB with a local ONNX model** (`all-MiniLM-L6-v2`). Document retrieval happens instantly on the local CPU.
3. **Multi-Stage Security Layer**: To protect against prompt injections, instructions overrides, or pirate-speak jailbreaks, the system runs input sanitization, checks for known injection signatures, and utilizes **cryptographic canary tokens** to detect when context limits are bypassed.
4. **Provider-Agnostic LLM Client**: Built using **LiteLLM**, allowing the system to switch between OpenAI (GPT-4o), Anthropic (Claude), or local open-source models (via Ollama) with a single environment variable change.

---

## Setup

```bash
# 1. Clone and enter the project
cd support-triage-agent

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -e ".[dev]"

# 4. Configure environment
cp .env.example .env
# Edit .env with your LLM API keys if running the live agent UI
```

---

## Running & Testing

### 1. Ingest Support Documents
To chunk and index all product documentation into the local database:
```bash
python -m src.rag.pipeline
```

### 2. Run the Interactive Terminal UI
To run the full terminal dashboard (showing live reasoning logs, incoming tickets, and human-in-the-loop approvals):
```bash
python -m src.main
```

### 3. Run the Demonstration Test
To quickly demonstrate the safety scanner, local RAG retrieval, and policy execution engine without requiring any API keys:
```bash
python test_demo.py
```

### 4. Run the Pytest Suite
```bash
python -m pytest
```

---

## Project Structure

```
├── config/           # YAML configuration (settings, products, prompts)
├── corpus/           # Support documentation per product (Markdown)
├── src/
│   ├── agent/        # Orchestrator + ReAct reasoning loop
│   ├── rag/          # Document ingestion + ChromaDB retrieval
│   ├── tools/        # Tool definitions, policy engine, implementations
│   ├── safety.py     # Prompt injection defense
│   ├── llm.py        # LLM client (LiteLLM wrapper)
│   ├── conversation.py  # Multi-turn history management
│   ├── db.py         # SQLite persistence + audit logging
│   ├── ui.py         # Textual terminal interface
│   └── main.py       # Entry point
├── tests/            # Test suite
└── test_demo.py      # Offline testing script
```
