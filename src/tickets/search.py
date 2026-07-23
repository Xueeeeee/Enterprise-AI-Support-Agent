from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

TICKETS_PATH = Path(os.getenv('TICKETS_PATH', 'data/tickets.json'))

DEFAULT_TOP_K = 5
DEFAULT_STATUSES = ['resolved', 'escalated']


def load_tickets() -> list[dict[str, Any]]:
    '''Load tickets from the JSON file.'''

    if not TICKETS_PATH.exists():
        raise FileNotFoundError(f'Tickets file not found: {TICKETS_PATH}')

    try:
        tickets = json.loads(TICKETS_PATH.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise RuntimeError(f'Invalid JSON in tickets file: {TICKETS_PATH}') from e

    if not isinstance(tickets, list):
        raise RuntimeError('Tickets file must contain a JSON list of tickets')

    return tickets


def tokenize_text(text: str) -> set[str]:
    '''Tokenize text into a set of words.'''

    return set(re.findall(r'[a-z0-9]+', text.casefold()))


def score_ticket(
    query_tokens: set[str],
    ticket: dict[str, Any],
) -> float:
    '''Score a ticket based on the query tokens.'''

    if not query_tokens:
        return 0.0

    field_weights = {
        'title': 4.0,
        'tags': 3.0,
        'resolution': 1.0,
    }

    weighted_score = 0.0
    max_score = sum(field_weights.values())

    fields = {
        'title': tokenize_text(ticket.get('title', '')),
        'tags': tokenize_text(' '.join(ticket.get('tags', []))),
        'resolution': tokenize_text(ticket.get('resolution', '')),
    }

    for field_name, tokens in fields.items():
        overlap = tokens.intersection(query_tokens)
        if not overlap:
            continue

        coverage = len(overlap) / len(query_tokens)
        weighted_score += coverage * field_weights[field_name]

    return weighted_score / max_score


def search_tickets(
    query: str,
    top_k: int = DEFAULT_TOP_K,
    status: str | None = None,
    tags: list[str] | None = None,
    statuses: list[str] | None = None,
) -> list[dict[str, Any]]:
    '''Search historical tickets for a query.

    Args:
        query: Natural-language search query.
        top_k: Maximum number of matches to return.
        status: Optional single status filter (MVP tool contract).
        tags: Optional list of tags; ticket must include all of them.
        statuses: Optional multi-status filter. Defaults to resolved/escalated
            when neither ``status`` nor ``statuses`` is provided.
    '''

    query_tokens = tokenize_text(query)
    if not query_tokens:
        raise ValueError('Query cannot be empty')

    if status is not None:
        allowed_statuses = [status]
    elif statuses is not None:
        allowed_statuses = statuses
    else:
        allowed_statuses = DEFAULT_STATUSES

    required_tags = {tag.casefold() for tag in (tags or [])}

    tickets = load_tickets()
    matches: list[dict[str, Any]] = []

    for ticket in tickets:
        if ticket.get('status') not in allowed_statuses:
            continue

        ticket_tags = {tag.casefold() for tag in ticket.get('tags', [])}
        if required_tags and not required_tags.issubset(ticket_tags):
            continue

        score = score_ticket(query_tokens, ticket)
        if score <= 0:
            continue

        matches.append(
            {
                'ticket_id': ticket['ticket_id'],
                'title': ticket['title'],
                'status': ticket['status'],
                'tags': ticket.get('tags', []),
                'created_at': ticket.get('created_at', ''),
                'resolution': ticket.get('resolution', ''),
                'related_kb_doc_id': ticket.get('related_kb_doc_id'),
                'score': score,
            }
        )

    matches.sort(key=lambda x: (x['score'], x['created_at']), reverse=True)
    return matches[:top_k]


if __name__ == '__main__':
    results = search_tickets('VPN error 809', top_k=3)
    for rank, result in enumerate(results, start=1):
        print(f'\nMatch {rank}:')
        print(f"Ticket ID: {result['ticket_id']}")
        print(f"Title: {result['title']}")
        print(f"Status: {result['status']}")
        print(f"Tags: {result['tags']}")
        print(f"Score: {result['score']:.4f}")
        print(f"Resolution: {result['resolution'][:200]}")
        print('-' * 50)
