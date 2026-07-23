# Enterprise AI Support Agent

A production-style internal IT support agent that answers employee questions from **trusted company knowledge** and **escalates to a ticket draft when evidence is insufficient**.

Built with **FastAPI + Gemini function calling + MCP-style tools + RAG (Chroma)**, with a citation-grounded response contract and an offline evaluation suite.

---

## Problem

Most enterprise knowledge already exists — it's fragmented across wikis, docs, runbooks, and ticketing systems. Employees spend more time _finding_ answers than solving the problem, and IT repeatedly fields the same VPN / SSO / password / license questions. A naive LLM chatbot makes this worse by **hallucinating** answers that sound right but aren't grounded in company policy.

This agent closes the gap:

- Retrieves answers from a **vetted internal knowledge base** and **cites sources** (`doc_id`, `chunk_id`, `quote`)
- Searches **historical tickets** for similar resolutions
- When evidence is weak or missing, **does not guess** — it creates a **ticket draft** for human follow-up

## Core principle: grounded or escalate

| Condition                                               | Behavior                                        |
| ------------------------------------------------------- | ----------------------------------------------- |
| Retrieved KB/ticket evidence supports an answer         | Answer **with citations**                       |
| Evidence is weak, missing, conflicting, or out of scope | State uncertainty and **create a ticket draft** |

---

## Architecture

```
   User / curl
        │
        ▼
┌──────────────────────┐        function calling        ┌──────────┐
│   Agent API          │ ─────────────────────────────▶ │  Gemini  │
│   (FastAPI /chat)    │ ◀───────────────────────────── │          │
└──────────┬───────────┘        tool decisions          └──────────┘
           │  MCP-style tools (same contracts as Tool Server)
           ▼
┌──────────────────────────────────────────────┐
│   Tools: search_kb · get_kb_doc              │
│          search_tickets · create_ticket_draft│
│   (+ FastAPI Tool Server on :7001 for demos) │
└───┬───────────────┬───────────────┬──────────┘
    ▼               ▼               ▼
┌─────────┐   ┌────────────┐   ┌────────────────────┐
│ Chroma  │   │ tickets.json│   │ ticket_drafts.json │
│ KB index│   │ (60)        │   │ (created drafts)   │
└─────────┘   └────────────┘   └────────────────────┘

        offline: python -m src.eval.run_eval  ──▶  eval/report.json
```

**Data flow:** `query → tool call(s) → evidence → grounded answer (+ citations) → optional ticket draft → offline eval`

| Layer                     | Role                                                                           |
| ------------------------- | ------------------------------------------------------------------------------ |
| **Agent API** (`:8000`)   | Accepts `query` + `session_id`, runs Gemini function calling, returns MVP JSON |
| **Gemini**                | Chooses tools and drafts the final grounded response                           |
| **Tool Server** (`:7001`) | Schema-typed, curl-testable tool endpoints (Pydantic contracts)                |
| **Data**                  | 15 KB docs → Chroma; 60 mock tickets; append-only ticket drafts                |
| **Eval**                  | 20 questions → `eval/report.json`                                              |

### Tech stack

| Layer   | Technology                                                  |
| ------- | ----------------------------------------------------------- |
| APIs    | FastAPI + Uvicorn                                           |
| LLM     | Google Gemini (`google-genai`) function calling             |
| RAG     | ChromaDB + sentence-transformers embeddings                 |
| Schemas | Pydantic (`src/tools/schemas.py`)                           |
| Tickets | JSON files (`data/tickets.json`, `data/ticket_drafts.json`) |
| Eval    | Offline suite → `eval/report.json`                          |

---

## Tools

| Tool                  | Input                                      | Output                                           |
| --------------------- | ------------------------------------------ | ------------------------------------------------ |
| `search_kb`           | `query`, `top_k`                           | `doc_id`, `chunk_id`, `score`, `heading`, `text` |
| `get_kb_doc`          | `doc_id`                                   | full markdown + metadata                         |
| `search_tickets`      | `query`, `status?`, `tags?`                | matching ticket summaries                        |
| `create_ticket_draft` | `title`, `description`, `priority`, `tags` | `draft_id` + saved record                        |
| `health`              | —                                          | `status`, `kb_index_exists`, `tickets_readable`  |

### Agent response contract (`POST /chat`)

```json
{
  "answer": "...",
  "citations": [
    { "doc_id": "vpn_setup", "chunk_id": "vpn_setup#03", "quote": "..." }
  ],
  "confidence": 0.0,
  "next_actions": ["..."],
  "ticket_draft": { "created": true, "draft_id": "DRF-0001" }
}
```

---

## Data

| Data           | Count                 | Contents                                                                   |
| -------------- | --------------------- | -------------------------------------------------------------------------- |
| KB docs        | **15** markdown files | VPN, SSO, MFA, password reset, licenses, Wi-Fi, printers, billing, etc.    |
| Tickets        | **60** records        | `title`, `status`, `tags`, `created_at`, `resolution`, `related_kb_doc_id` |
| Eval questions | **20**                | `pure_kb`, `kb_and_tickets`, `needs_ticket_draft`, `no_answer`             |

---

## Getting started

### Prerequisites

- Python 3.12+
- A Google Gemini API key ([AI Studio](https://aistudio.google.com/apikey))

### Installation

```bash
git clone https://github.com/Xueeeeee/Enterprise-AI-Support-Agent.git
cd Enterprise-AI-Support-Agent

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### Configuration

```bash
cp .env.example .env
```

Set at least:

```bash
GOOGLE_API_KEY=your_key_here
LLM_MODEL=gemini-flash-latest
```

### How to run

```bash
# 1. Build the KB index (required once, or after KB changes)
python -m src.rag.build_index

# 2. Tool Server (optional for curl demos; agent can call tools in-process)
uvicorn src.mcp_server.server:app --host 127.0.0.1 --port 7001

# 3. Agent API
uvicorn src.agent_api.main:app --host 127.0.0.1 --port 8000

# 4. Demo chat
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "How do I fix VPN error 809?", "session_id": "demo-1"}'

# 5. Offline evaluation
python -m src.eval.run_eval --sleep 1    # writes eval/report.json
```

CLI smoke test (no server):

```bash
python -m src.agent_api.agent "How do I fix VPN error 809?"
```

Tool Server demos:

```bash
curl http://127.0.0.1:7001/health

curl -X POST http://127.0.0.1:7001/tools/search_kb \
  -H "Content-Type: application/json" \
  -d '{"query": "How do I fix VPN error 809?", "top_k": 3}'
```

Interactive docs: http://127.0.0.1:8000/docs and http://127.0.0.1:7001/docs

---

## Sample response

```json
{
  "answer": "VPN Error 809 is typically caused by a firewall or your ISP blocking the VPN connection. Try switching networks (e.g. a mobile hotspot) or contact your ISP. If it continues after multiple attempts, escalate to Corporate Network Operations with your username, OS, VPN client version, and a screenshot.",
  "citations": [
    {
      "doc_id": "VPN_setup",
      "chunk_id": "VPN_setup#004",
      "quote": "Error 809 | Firewall or ISP blocking VPN | Switch networks or contact ISP"
    },
    {
      "doc_id": "VPN_setup",
      "chunk_id": "VPN_setup#005",
      "quote": "Error 809 continues after multiple attempts."
    }
  ],
  "confidence": 0.9,
  "next_actions": [
    "Try a different network or mobile hotspot",
    "Contact your ISP if VPN traffic may be blocked",
    "Escalate to Corporate Network Operations if the issue persists"
  ],
  "ticket_draft": { "created": false, "draft_id": null },
  "session_id": "cli-demo",
  "tool_calls": ["search_kb", "search_tickets", "get_kb_doc"]
}
```

---

## Evaluation

```bash
python -m src.eval.run_eval --sleep 1
```

Latest run (`eval/report.json`):

| Metric                     | Result                                                   |
| -------------------------- | -------------------------------------------------------- |
| **Pass rate**              | **100% (20/20)**                                         |
| **Citation coverage**      | **1.0** (all citation-expected cases cited sources)      |
| **Ticket creation recall** | **1.0** (all escalate / no-answer cases created a draft) |
| **Avg latency**            | ~7.9s per question                                       |

### By category

| Category             | Pass rate  | Notes                                                        |
| -------------------- | ---------- | ------------------------------------------------------------ |
| `pure_kb`            | 6/6 (100%) | Grounded how-to answers with citations                       |
| `kb_and_tickets`     | 5/5 (100%) | KB + historical tickets for troubleshooting / recovery       |
| `needs_ticket_draft` | 4/4 (100%) | Explicit escalations create drafts                           |
| `no_answer`          | 5/5 (100%) | Evidence-based escalate when KB does not specifically answer |

### What improved

- Escalation is **evidence-based** (retrieval strength + whether chunks specifically answer the question), not topic keyword lists
- Weak retrieval triggers a one-time escalate-vs-cite nudge; a safety net creates a draft if the model still finishes without citations on weak evidence
- Strong KB hits also nudge **`search_tickets`** once so recovery / troubleshooting answers use historical tickets as well as docs
- Avoids over-escalating normal IT how-to questions while still refusing unsupported / sensitive / fictional asks

---

## Trade-offs

- **JSON + Chroma + FastAPI** keep the MVP closed-loop easy to clone and demo. Later: Postgres for tickets, managed vector DB, real ticketing API.
- **MCP-style Tool Server over FastAPI** (not full MCP SDK yet) stays schema-clear and curl-testable; swap-in path to standard MCP transport is straightforward.
- **Gemini function calling** (vs. a heavy agent framework) keeps tool decisions transparent for eval and debugging.
- **In-process tool calls from the Agent API** avoid requiring both servers for demos; the Tool Server remains the external contract for integration tests.
- **Offline eval heuristics** (citations, tools, ticket flags, latency) — not a full LLM-as-judge yet.
- **Escalation policy** uses retrieval score + “does this chunk specifically answer the question?” rather than hard-coded topic deny-lists, so new out-of-scope asks generalize without prompt rewrites.

---

## Project structure

```
Enterprise-AI-Support-Agent/
├── src/
│   ├── agent_api/
│   │   ├── main.py          # FastAPI Agent API — POST /chat
│   │   ├── agent.py         # Gemini function-calling loop
│   │   └── tools.py         # Tool wrappers used by the agent
│   ├── mcp_server/
│   │   └── server.py        # MCP-style Tool Server (:7001)
│   ├── rag/
│   │   ├── chunker.py       # Markdown section chunking
│   │   ├── build_index.py   # Embed + persist Chroma index
│   │   └── retriever.py     # KB search + get_kb_doc
│   ├── tickets/
│   │   ├── search.py        # Historical ticket search
│   │   └── draft.py         # create_ticket_draft → JSON
│   ├── tools/
│   │   └── schemas.py       # Shared Pydantic request/response models
│   └── eval/
│       └── run_eval.py      # Offline eval → eval/report.json
├── data/
│   ├── kb_docs/             # 15 markdown KB articles
│   ├── tickets.json         # 60 mock tickets
│   └── ticket_drafts.json   # Created drafts (runtime)
├── eval/
│   ├── questions.json       # 20 scored questions
│   └── report.json          # Latest eval output
├── requirements.txt
├── .env.example
└── README.md
```

---

## License

Distributed under the [MIT License](LICENSE). © 2026 Chenbing Xue.
