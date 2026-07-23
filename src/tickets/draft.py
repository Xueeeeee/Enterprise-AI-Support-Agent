from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TICKET_DRAFTS_PATH = Path(
    os.getenv('TICKET_DRAFTS_PATH', 'data/ticket_drafts.json')
)

ALLOWED_PRIORITIES = {'P1', 'P2', 'P3', 'P4'}


def load_ticket_drafts() -> list[dict[str, Any]]:
    '''Load ticket drafts from the JSON file.'''

    if not TICKET_DRAFTS_PATH.exists():
        TICKET_DRAFTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        TICKET_DRAFTS_PATH.write_text('[]', encoding='utf-8')
        return []

    try:
        drafts = json.loads(TICKET_DRAFTS_PATH.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise RuntimeError(
            f'Invalid JSON in ticket drafts file: {TICKET_DRAFTS_PATH}'
        ) from e

    if not isinstance(drafts, list):
        raise RuntimeError('Ticket drafts file must contain a JSON list')

    return drafts


def save_ticket_drafts(drafts: list[dict[str, Any]]) -> None:
    '''Persist ticket drafts to disk.'''

    TICKET_DRAFTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    TICKET_DRAFTS_PATH.write_text(
        json.dumps(drafts, indent=2, ensure_ascii=False) + '\n',
        encoding='utf-8',
    )


def next_draft_id(drafts: list[dict[str, Any]]) -> str:
    '''Generate the next draft ID in DRF-0001 format.'''

    max_num = 0
    for draft in drafts:
        draft_id = draft.get('draft_id', '')
        if not isinstance(draft_id, str) or not draft_id.startswith('DRF-'):
            continue
        suffix = draft_id.removeprefix('DRF-')
        if suffix.isdigit():
            max_num = max(max_num, int(suffix))

    return f'DRF-{max_num + 1:04d}'


def create_ticket_draft(
    title: str,
    description: str,
    priority: str = 'P3',
    tags: list[str] | None = None,
) -> dict[str, Any]:
    '''Create a support ticket draft and append it to ticket_drafts.json.

      input  — title, description, priority, tags
      output — draft_id + saved record
    '''

    title = title.strip()
    description = description.strip()
    priority = priority.strip().upper()

    if not title:
        raise ValueError('title cannot be empty')
    if not description:
        raise ValueError('description cannot be empty')
    if priority not in ALLOWED_PRIORITIES:
        raise ValueError(
            f'priority must be one of {sorted(ALLOWED_PRIORITIES)}, got {priority!r}'
        )

    clean_tags = [tag.strip() for tag in (tags or []) if tag.strip()]

    drafts = load_ticket_drafts()
    draft_id = next_draft_id(drafts)

    record = {
        'draft_id': draft_id,
        'title': title,
        'description': description,
        'priority': priority,
        'tags': clean_tags,
        'status': 'draft',
        'created_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    }

    drafts.append(record)
    save_ticket_drafts(drafts)

    return {
        'draft_id': draft_id,
        'record': record,
    }


if __name__ == '__main__':
    result = create_ticket_draft(
        title='VPN error 809 persists after client update',
        description=(
            'Employee still sees error 809 after updating SecureConnect '
            'and retrying MFA. Needs Network Operations follow-up.'
        ),
        priority='P2',
        tags=['vpn', 'error-809', 'escalation'],
    )
    print(json.dumps(result, indent=2))
