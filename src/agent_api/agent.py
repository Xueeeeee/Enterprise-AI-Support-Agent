from __future__ import annotations

import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.agent_api.tools import (
    create_ticket_draft,
    get_kb_doc,
    search_kb,
    search_tickets,
)
from src.tools.schemas import ChatResponse, Citation, TicketDraftInfo

load_dotenv()

LLM_MODEL = os.getenv('LLM_MODEL', 'gemini-flash-latest')
LLM_TEMPERATURE = float(os.getenv('LLM_TEMPERATURE', '0.1'))
CONFIDENCE_THRESHOLD = float(os.getenv('CONFIDENCE_THRESHOLD', '0.35'))
MAX_TOOL_ROUNDS = 6

SYSTEM_INSTRUCTION = '''You are an enterprise IT support agent for Acme Corporation.

Use tools to gather evidence before answering. Never claim tools are broken unless a tool
response contains an "error" field.

Tools:
- search_kb: internal knowledge-base chunks (primary source for IT how-to answers)
- get_kb_doc: full KB document when you need more context
- search_tickets: similar historical tickets and resolutions
- create_ticket_draft: escalate when you CANNOT answer from retrieved evidence

Tool selection:
- Always start with search_kb for IT questions.
- Also call search_tickets for troubleshooting, account recovery/lockouts, recurring failures,
  or questions about whether a similar issue has happened before — even when KB already
  has a procedure. Use ticket resolutions to reinforce (not invent) the answer.
- Use get_kb_doc when a search_kb hit needs fuller context.

Answer vs escalate (decide from evidence, not topic lists):
- **Answer (no ticket)** when retrieved KB chunks specifically support a correct answer.
  Cite them (doc_id, chunk_id, quote). Set ticket_draft.created=false.
- **Escalate (create_ticket_draft)** when, after searching:
  • retrieved chunks do not specifically answer this question, OR
  • results only share keywords but not the same product/policy/procedure, OR
  • the user asks for confidential data that is not appropriate to answer from IT KB, OR
  • the user explicitly asks to open / escalate / file a ticket

Never invent procedures, credentials, policies, or product details that are not in the tool results.
Keyword overlap alone is not enough — if the KB does not contain the specific answer, escalate.
Do not create a ticket just because you searched — only when evidence is insufficient to answer.

When escalating: call create_ticket_draft, set ticket_draft.created=true with the draft_id,
citations=[], confidence <= 0.3, and explain the handoff in answer.

Return ONLY valid JSON (no markdown fences):
{
  "answer": "string",
  "citations": [{"doc_id": "string", "chunk_id": "string", "quote": "short quote"}],
  "confidence": 0.0,
  "next_actions": ["string"],
  "ticket_draft": {"created": false, "draft_id": null}
}

Confidence: >=0.7 strong KB match; 0.4-0.69 partial; <0.4 insufficient (escalate).
'''

TOOL_MAP = {
    'search_kb': search_kb,
    'get_kb_doc': get_kb_doc,
    'search_tickets': search_tickets,
    'create_ticket_draft': create_ticket_draft,
}

TOOL_DECLARATIONS = [
    types.FunctionDeclaration(
        name='search_kb',
        description=(
            'Search the internal knowledge base for relevant document chunks. '
            'Use for IT how-to questions (VPN, SSO, password reset, MFA, licensing).'
        ),
        parameters_json_schema={
            'type': 'object',
            'properties': {
                'query': {'type': 'string', 'description': 'Search query'},
                'top_k': {
                    'type': 'integer',
                    'description': 'Number of chunks to return',
                    'default': 5,
                },
            },
            'required': ['query'],
        },
    ),
    types.FunctionDeclaration(
        name='get_kb_doc',
        description='Fetch the full markdown content of one KB document by doc_id.',
        parameters_json_schema={
            'type': 'object',
            'properties': {
                'doc_id': {
                    'type': 'string',
                    'description': 'Document ID from search_kb, e.g. VPN_setup',
                },
            },
            'required': ['doc_id'],
        },
    ),
    types.FunctionDeclaration(
        name='search_tickets',
        description=(
            'Search historical support tickets by title, tags, and resolution. '
            'Use together with search_kb for troubleshooting, account lockout/recovery, '
            'recurring failures, or when asking whether a similar issue has happened before.'
        ),
        parameters_json_schema={
            'type': 'object',
            'properties': {
                'query': {'type': 'string'},
                'top_k': {'type': 'integer', 'default': 5},
                'status': {
                    'type': 'string',
                    'description': 'Optional status filter, e.g. resolved',
                },
                'tags': {
                    'type': 'array',
                    'items': {'type': 'string'},
                    'description': 'Optional tags; ticket must include all',
                },
            },
            'required': ['query'],
        },
    ),
    types.FunctionDeclaration(
        name='create_ticket_draft',
        description=(
            'Create a support ticket draft when retrieved evidence does not specifically '
            'answer the question, or the user asks to escalate. Prefer this over inventing '
            'an unsupported answer.'
        ),
        parameters_json_schema={
            'type': 'object',
            'properties': {
                'title': {'type': 'string'},
                'description': {'type': 'string'},
                'priority': {
                    'type': 'string',
                    'enum': ['P1', 'P2', 'P3', 'P4'],
                    'default': 'P3',
                },
                'tags': {
                    'type': 'array',
                    'items': {'type': 'string'},
                },
            },
            'required': ['title', 'description'],
        },
    ),
]


def _get_api_key() -> str:
    api_key = (os.getenv('GOOGLE_API_KEY') or '').strip()
    if not api_key:
        raise RuntimeError(
            'GOOGLE_API_KEY is not set. Copy .env.example to .env and add your key.'
        )
    return api_key


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\s*', '', text)
        text = re.sub(r'\s*```$', '', text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r'\{.*\}', text, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


def _to_chat_response(
    payload: dict[str, Any],
    session_id: str,
    tool_calls: list[str],
) -> ChatResponse:
    citations_raw = payload.get('citations') or []
    citations = [
        Citation(
            doc_id=str(item.get('doc_id', '')),
            chunk_id=str(item.get('chunk_id', '')),
            quote=str(item.get('quote', '')),
        )
        for item in citations_raw
        if isinstance(item, dict)
    ]

    ticket_raw = payload.get('ticket_draft') or {}
    if not isinstance(ticket_raw, dict):
        ticket_raw = {}

    draft_id = ticket_raw.get('draft_id')
    created = bool(ticket_raw.get('created')) or bool(draft_id)

    confidence = float(payload.get('confidence', 0.0))
    confidence = max(0.0, min(1.0, confidence))

    answer = str(payload.get('answer') or '').strip()
    next_actions = [
        str(action)
        for action in (payload.get('next_actions') or [])
        if str(action).strip()
    ]

    if not citations and not created and confidence >= CONFIDENCE_THRESHOLD:
        confidence = min(confidence, CONFIDENCE_THRESHOLD - 0.01)
        if not answer:
            answer = (
                'I do not have enough trusted evidence to answer confidently. '
                'Please provide more detail or ask me to open a support ticket.'
            )
        if 'Open a support ticket' not in next_actions:
            next_actions.append('Ask me to create a ticket draft for IT follow-up')

    return ChatResponse(
        answer=answer
        or 'I could not produce a grounded answer from the available tools.',
        citations=citations,
        confidence=confidence,
        next_actions=next_actions,
        ticket_draft=TicketDraftInfo(
            created=created,
            draft_id=str(draft_id) if draft_id else None,
        ),
        session_id=session_id,
        tool_calls=tool_calls,
    )


def _function_calls_from_response(response: Any) -> list[Any]:
    calls: list[Any] = []
    if not getattr(response, 'candidates', None):
        return calls
    content = response.candidates[0].content
    if not content or not content.parts:
        return calls
    for part in content.parts:
        if getattr(part, 'function_call', None) and part.function_call.name:
            calls.append(part.function_call)
    return calls


def _run_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name not in TOOL_MAP:
        return {'error': f'Unknown tool: {name}'}
    try:
        clean_args = dict(args or {})
        # Drop nullish optional values Gemini may send explicitly
        clean_args = {k: v for k, v in clean_args.items() if v is not None}
        return TOOL_MAP[name](**clean_args)
    except Exception as exc:
        return {'error': str(exc)}


def _raise_gemini_error(exc: Exception) -> None:
    message = str(exc)
    if '401' in message or 'UNAUTHENTICATED' in message or 'API key' in message:
        raise RuntimeError(
            'Gemini authentication failed. Create a new key in Google AI Studio, '
            'update GOOGLE_API_KEY in .env, and retry.'
        ) from exc
    if '429' in message or 'RESOURCE_EXHAUSTED' in message:
        raise RuntimeError(
            'Gemini quota exceeded for this model/project. '
            'Wait and retry, switch LLM_MODEL (e.g. gemini-flash-latest), '
            'or enable billing in Google AI Studio / Cloud.'
        ) from exc
    raise RuntimeError(f'Gemini request failed: {exc}') from exc


def _force_ticket_draft(query: str, tool_calls: list[str]) -> dict[str, Any]:
    '''Deterministic escalation when the model fails to create a draft.'''

    draft = create_ticket_draft(
        title=f'Support request: {query[:80]}',
        description=(
            'Automated escalation: the agent could not find sufficient trusted KB/ticket '
            f'evidence to answer confidently.\n\nUser query:\n{query}'
        ),
        priority='P3',
        tags=['auto-escalation', 'insufficient-evidence'],
    )
    tool_calls.append('create_ticket_draft')
    return draft


def _should_auto_escalate(
    tool_calls: list[str],
    text: str,
    kb_top_score: float,
) -> bool:
    '''Evidence-based safety net: escalate when retrieval is weak and no grounded answer.

    Does not depend on query topic keywords — any unsupported question qualifies.
    '''

    if 'create_ticket_draft' in tool_calls:
        return False
    if not tool_calls:
        return False

    evidence_is_weak = kb_top_score < CONFIDENCE_THRESHOLD

    if text.strip():
        try:
            payload = _extract_json(text)
        except (json.JSONDecodeError, AttributeError):
            return evidence_is_weak

        citations = payload.get('citations') or []
        ticket = payload.get('ticket_draft') or {}
        if citations:
            return False
        if ticket.get('created') or ticket.get('draft_id'):
            return False

        confidence = float(payload.get('confidence', 0.0) or 0.0)
        # Answered without citations: escalate only if retrieval was weak or model
        # already admits low confidence.
        return evidence_is_weak or confidence < CONFIDENCE_THRESHOLD

    # Empty / stalled final response after tools ran
    return evidence_is_weak


def run_support_agent(query: str, session_id: str = 'default') -> ChatResponse:
    '''Run one Gemini function-calling turn and return the MVP chat JSON.'''

    client = genai.Client(api_key=_get_api_key())
    tools = [types.Tool(function_declarations=TOOL_DECLARATIONS)]
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=LLM_TEMPERATURE,
        tools=tools,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(
            disable=True,
        ),
    )

    contents: list[types.Content] = [
        types.Content(
            role='user',
            parts=[
                types.Part.from_text(
                    text=(
                        f'session_id: {session_id}\n'
                        f'user_query: {query}\n\n'
                        'Call search_kb, and also search_tickets for troubleshooting / '
                        'recovery / similar-incident questions. '
                        'If retrieved chunks specifically answer the question, respond with '
                        'citations and ticket_draft.created=false. If evidence does not '
                        'support an answer, call create_ticket_draft — do not invent. '
                        'Return ONLY the final JSON object.'
                    )
                )
            ],
        )
    ]

    tool_calls: list[str] = []
    kb_top_score = 0.0
    weak_evidence_nudge_sent = False
    tickets_nudge_sent = False

    try:
        response = client.models.generate_content(
            model=LLM_MODEL,
            contents=contents,
            config=config,
        )
    except Exception as exc:
        _raise_gemini_error(exc)

    for _ in range(MAX_TOOL_ROUNDS):
        function_calls = _function_calls_from_response(response)
        if not function_calls:
            break

        if response.candidates and response.candidates[0].content:
            contents.append(response.candidates[0].content)

        response_parts: list[types.Part] = []
        for function_call in function_calls:
            name = function_call.name
            args = dict(function_call.args or {})
            tool_calls.append(name)
            result = _run_tool(name, args)
            if name == 'search_kb':
                scores = [
                    float(r.get('score', 0))
                    for r in result.get('results', [])
                    if isinstance(r, dict)
                ]
                if scores:
                    kb_top_score = max(kb_top_score, max(scores))
            response_parts.append(
                types.Part.from_function_response(
                    name=name,
                    response={'result': result},
                )
            )

        contents.append(types.Content(role='user', parts=response_parts))

        # Evidence-based nudge (once): weak retrieval → prefer escalate over inventing
        if (
            not weak_evidence_nudge_sent
            and kb_top_score > 0
            and kb_top_score < CONFIDENCE_THRESHOLD
            and 'create_ticket_draft' not in tool_calls
            and 'search_kb' in tool_calls
        ):
            weak_evidence_nudge_sent = True
            contents.append(
                types.Content(
                    role='user',
                    parts=[
                        types.Part.from_text(
                            text=(
                                f'Top KB retrieval score is {kb_top_score:.3f} '
                                f'(below {CONFIDENCE_THRESHOLD}). If the returned chunks do '
                                'not specifically answer the user question, call '
                                'create_ticket_draft now instead of inventing an answer. '
                                'If they do answer it, cite them and do not create a ticket.'
                            )
                        )
                    ],
                )
            )
        # Strong KB hit but no ticket search yet → also check historical tickets once
        elif (
            not tickets_nudge_sent
            and kb_top_score >= CONFIDENCE_THRESHOLD
            and 'search_kb' in tool_calls
            and 'search_tickets' not in tool_calls
            and 'create_ticket_draft' not in tool_calls
        ):
            tickets_nudge_sent = True
            contents.append(
                types.Content(
                    role='user',
                    parts=[
                        types.Part.from_text(
                            text=(
                                'Also call search_tickets for similar historical resolutions '
                                'before finalizing. Then return ONLY the final JSON with '
                                'citations (ticket_draft.created=false unless escalating).'
                            )
                        )
                    ],
                )
            )

        try:
            response = client.models.generate_content(
                model=LLM_MODEL,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            _raise_gemini_error(exc)

    text = (response.text or '').strip()

    # Final JSON-only turn after tool evidence is in the conversation
    if tool_calls and not text:
        contents.append(
            types.Content(
                role='user',
                parts=[
                    types.Part.from_text(
                        text=(
                            'Using the tool results above, return ONLY the final JSON object. '
                            'Include citations when KB evidence supports the answer.'
                        )
                    )
                ],
            )
        )
        try:
            response = client.models.generate_content(
                model=LLM_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=LLM_TEMPERATURE,
                    response_mime_type='application/json',
                ),
            )
            text = (response.text or '').strip()
        except Exception as exc:
            _raise_gemini_error(exc)

    # If the model never called tools, force one search_kb pass then ask again
    if not tool_calls:
        kb_result = search_kb(query=query, top_k=5)
        tool_calls.append('search_kb')
        forced_prompt = (
            f'session_id: {session_id}\n'
            f'user_query: {query}\n\n'
            'Tool result from search_kb:\n'
            f'{json.dumps(kb_result, ensure_ascii=False)}\n\n'
            'Using ONLY this evidence, return ONLY the final JSON object with citations '
            'if the KB answers the question (ticket_draft.created=false).'
        )
        try:
            response = client.models.generate_content(
                model=LLM_MODEL,
                contents=forced_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=LLM_TEMPERATURE,
                    response_mime_type='application/json',
                ),
            )
            text = (response.text or '').strip()
        except Exception as exc:
            _raise_gemini_error(exc)

    # Safety net: weak retrieval + no grounded answer → escalate (any topic)
    if _should_auto_escalate(tool_calls, text, kb_top_score):
        draft = _force_ticket_draft(query, tool_calls)
        draft_id = draft['draft_id']
        return ChatResponse(
            answer=(
                'I do not have enough trusted internal evidence to answer this confidently. '
                f'I created support ticket draft {draft_id} for human follow-up.'
            ),
            citations=[],
            confidence=0.15,
            next_actions=[
                'Wait for IT to follow up on the ticket draft',
                'Provide any extra screenshots or context if requested',
            ],
            ticket_draft=TicketDraftInfo(created=True, draft_id=draft_id),
            session_id=session_id,
            tool_calls=tool_calls,
        )

    if not text:
        return ChatResponse(
            answer=(
                'I could not generate a grounded response. '
                'Please retry or ask me to create a ticket draft.'
            ),
            citations=[],
            confidence=0.0,
            next_actions=['Retry the question', 'Create a ticket draft'],
            ticket_draft=TicketDraftInfo(created=False, draft_id=None),
            session_id=session_id,
            tool_calls=tool_calls,
        )

    try:
        payload = _extract_json(text)
    except (json.JSONDecodeError, AttributeError):
        return ChatResponse(
            answer=text,
            citations=[],
            confidence=0.0,
            next_actions=['Ask for a citation-backed answer or ticket draft'],
            ticket_draft=TicketDraftInfo(created=False, draft_id=None),
            session_id=session_id,
            tool_calls=tool_calls,
        )

    return _to_chat_response(payload, session_id=session_id, tool_calls=tool_calls)


if __name__ == '__main__':
    import sys

    question = (
        sys.argv[1]
        if len(sys.argv) > 1
        else 'How do I fix VPN error 809?'
    )
    try:
        result = run_support_agent(question, session_id='cli-demo')
        print(json.dumps(result.model_dump(), indent=2))
    except Exception as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        raise SystemExit(1) from exc
