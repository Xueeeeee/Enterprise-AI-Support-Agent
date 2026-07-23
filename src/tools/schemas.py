from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TicketPriority = Literal['P1', 'P2', 'P3', 'P4']


# ── Shared / health ──────────────────────────────────────────


class HealthResponse(BaseModel):
    status: str
    kb_index_exists: bool
    tickets_readable: bool = True


# ── search_kb ────────────────────────────────────────────────


class SearchKBRequest(BaseModel):
    query: str = Field(..., description='Natural-language KB search query', min_length=1)
    top_k: int = Field(5, description='Number of chunks to return', ge=1, le=10)


class KBSearchResult(BaseModel):
    doc_id: str
    chunk_id: str
    score: float
    heading: str
    text: str
    title: str | None = None
    source: str | None = None


class SearchKBResponse(BaseModel):
    query: str
    results: list[KBSearchResult]


# ── get_kb_doc ───────────────────────────────────────────────


class GetKBDocRequest(BaseModel):
    doc_id: str = Field(
        ...,
        description='Document ID returned by search_kb (e.g. VPN_setup)',
        min_length=1,
    )


class GetKBDocResponse(BaseModel):
    doc_id: str
    title: str
    source: str
    content: str


# ── search_tickets ───────────────────────────────────────────


class SearchTicketsRequest(BaseModel):
    query: str = Field(..., description='Natural-language ticket search query', min_length=1)
    top_k: int = Field(5, description='Number of tickets to return', ge=1, le=20)
    status: str | None = Field(
        None,
        description='Optional status filter (e.g. resolved, escalated)',
    )
    tags: list[str] | None = Field(
        None,
        description='Optional tags; ticket must include all of them',
    )


class TicketSearchResult(BaseModel):
    ticket_id: str
    title: str
    status: str
    tags: list[str]
    created_at: str
    resolution: str
    related_kb_doc_id: str | None = None
    score: float


class SearchTicketsResponse(BaseModel):
    query: str
    results: list[TicketSearchResult]


# ── create_ticket_draft ──────────────────────────────────────


class CreateTicketDraftRequest(BaseModel):
    title: str = Field(..., description='Short ticket title', min_length=1)
    description: str = Field(
        ...,
        description='Detailed issue description and context',
        min_length=1,
    )
    priority: TicketPriority = Field(
        'P3',
        description='Ticket priority: P1, P2, P3, or P4',
    )
    tags: list[str] = Field(
        default_factory=list,
        description='Optional tags for routing/search',
    )


class TicketDraftRecord(BaseModel):
    draft_id: str
    title: str
    description: str
    priority: TicketPriority
    tags: list[str]
    status: str
    created_at: str


class CreateTicketDraftResponse(BaseModel):
    draft_id: str
    record: TicketDraftRecord


# ── Agent API /chat ──────────────────────────────────────────


class ChatRequest(BaseModel):
    query: str = Field(..., description='Employee support question', min_length=1)
    session_id: str = Field(
        'default',
        description='Conversation/session identifier',
        min_length=1,
    )


class Citation(BaseModel):
    doc_id: str
    chunk_id: str
    quote: str


class TicketDraftInfo(BaseModel):
    created: bool = False
    draft_id: str | None = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    next_actions: list[str] = Field(default_factory=list)
    ticket_draft: TicketDraftInfo = Field(default_factory=TicketDraftInfo)
    session_id: str | None = None
    tool_calls: list[str] = Field(
        default_factory=list,
        description='Tools invoked during this turn (for debugging/eval)',
    )