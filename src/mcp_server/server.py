from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException

from src.rag.retriever import KnowledgeBaseRetriever
from src.tickets.draft import create_ticket_draft as create_ticket_draft_tool
from src.tickets.search import TICKETS_PATH, search_tickets as search_tickets_tool
from src.tools.schemas import (
    CreateTicketDraftRequest,
    CreateTicketDraftResponse,
    GetKBDocRequest,
    GetKBDocResponse,
    HealthResponse,
    SearchKBRequest,
    SearchKBResponse,
    SearchTicketsRequest,
    SearchTicketsResponse,
)

app = FastAPI(
    title='Enterprise AI Support Tool Server',
    version='0.1.0',
)

retriever = KnowledgeBaseRetriever()


@app.get('/health', response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status='OK',
        kb_index_exists=True,
        tickets_readable=Path(TICKETS_PATH).exists(),
    )


@app.post('/tools/search_kb', response_model=SearchKBResponse)
def search_kb(request: SearchKBRequest) -> SearchKBResponse:
    try:
        results = retriever.search_kb(request.query, request.top_k)
        return SearchKBResponse(query=request.query, results=results)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post('/tools/get_kb_doc', response_model=GetKBDocResponse)
def get_kb_doc(request: GetKBDocRequest) -> GetKBDocResponse:
    try:
        return GetKBDocResponse(**retriever.get_kb_doc(request.doc_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=exc.args[0]) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post('/tools/search_tickets', response_model=SearchTicketsResponse)
def search_tickets(request: SearchTicketsRequest) -> SearchTicketsResponse:
    try:
        results = search_tickets_tool(
            query=request.query,
            top_k=request.top_k,
            status=request.status,
            tags=request.tags,
        )
        return SearchTicketsResponse(query=request.query, results=results)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post('/tools/create_ticket_draft', response_model=CreateTicketDraftResponse)
def create_ticket_draft(
    request: CreateTicketDraftRequest,
) -> CreateTicketDraftResponse:
    try:
        result = create_ticket_draft_tool(
            title=request.title,
            description=request.description,
            priority=request.priority,
            tags=request.tags,
        )
        return CreateTicketDraftResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
