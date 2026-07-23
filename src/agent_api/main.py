from __future__ import annotations

from fastapi import FastAPI, HTTPException

from src.agent_api.agent import run_support_agent
from src.tools.schemas import ChatRequest, ChatResponse, HealthResponse

app = FastAPI(
    title='Enterprise AI Support Agent API',
    version='0.1.0',
)


@app.get('/health', response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status='OK',
        kb_index_exists=True,
        tickets_readable=True,
    )


@app.post('/chat', response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        return run_support_agent(
            query=request.query,
            session_id=request.session_id,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
