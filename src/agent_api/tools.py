from __future__ import annotations

import json
from typing import Any

from src.rag.retriever import KnowledgeBaseRetriever
from src.tickets.draft import create_ticket_draft as create_ticket_draft_impl
from src.tickets.search import search_tickets as search_tickets_impl

_retriever: KnowledgeBaseRetriever | None = None


def _get_retriever() -> KnowledgeBaseRetriever:
    global _retriever
    if _retriever is None:
        _retriever = KnowledgeBaseRetriever()
    return _retriever


def search_kb(query: str, top_k: int = 5) -> dict[str, Any]:
    '''Search the internal knowledge base for relevant document chunks.

    Use this for IT support how-to questions (VPN, SSO, password reset,
    licensing, MFA, etc.). Returns ranked chunks with doc_id, chunk_id,
    score, heading, and text that can be cited in the final answer.
    '''
    results = _get_retriever().search_kb(query=query, top_k=top_k)
    return {'query': query, 'results': results}


def get_kb_doc(doc_id: str) -> dict[str, Any]:
    '''Fetch the full markdown content of one knowledge-base document by doc_id.

    Use after search_kb when you need more context from a promising document.
    '''
    return _get_retriever().get_kb_doc(doc_id)


def search_tickets(
    query: str,
    top_k: int = 5,
    status: str | None = None,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    '''Search historical support tickets by title, tags, and resolution.

    Use for questions about past similar incidents or known resolutions.
    Optional status filter examples: resolved, escalated.
    '''
    results = search_tickets_impl(
        query=query,
        top_k=top_k,
        status=status,
        tags=tags,
    )
    return {'query': query, 'results': results}


def create_ticket_draft(
    title: str,
    description: str,
    priority: str = 'P3',
    tags: list[str] | None = None,
) -> dict[str, Any]:
    '''Create a support ticket draft when evidence is insufficient to answer.

    Use when the knowledge base and tickets do not provide enough evidence,
    or when the user explicitly asks to escalate / open a ticket.
    '''
    return create_ticket_draft_impl(
        title=title,
        description=description,
        priority=priority,
        tags=tags,
    )


AGENT_TOOLS = [search_kb, get_kb_doc, search_tickets, create_ticket_draft]


def tools_as_json_safe(payload: Any) -> str:
    '''Serialize tool results for Gemini function responses.'''
    return json.dumps(payload, ensure_ascii=False, default=str)
