from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.agent_api.agent import CONFIDENCE_THRESHOLD, run_support_agent
from src.tools.schemas import ChatResponse

QUESTIONS_PATH = Path('eval/questions.json')
REPORT_PATH = Path('eval/report.json')


def load_questions(path: Path = QUESTIONS_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f'Eval questions not found: {path}')
    questions = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(questions, list) or not questions:
        raise RuntimeError('questions.json must be a non-empty JSON list')
    return questions


def _citation_doc_ids(response: ChatResponse) -> set[str]:
    return {c.doc_id for c in response.citations if c.doc_id}


def score_case(
    question: dict[str, Any],
    response: ChatResponse,
    latency_ms: float,
    error: str | None = None,
) -> dict[str, Any]:
    '''Score one eval question against MVP expectations.'''

    expect_citations = bool(question.get('expect_citations'))
    expect_ticket = bool(question.get('expect_ticket_draft'))
    expect_tools = set(question.get('expect_tools') or [])
    relevant_docs = set(question.get('relevant_doc_ids') or [])

    tool_calls = list(response.tool_calls)
    cited_docs = _citation_doc_ids(response)
    ticket_created = bool(response.ticket_draft.created)

    has_citations = len(response.citations) > 0
    citation_ok = has_citations if expect_citations else (not has_citations or True)
    # For expect_citations=false (no_answer / escalate), citations may still appear
    # from exploratory search; do not hard-fail solely on that.
    if expect_citations:
        citation_ok = has_citations
    else:
        citation_ok = True

    ticket_ok = ticket_created == expect_ticket

    tools_ok = expect_tools.issubset(set(tool_calls)) if expect_tools else True

    doc_hit = False
    if expect_citations and relevant_docs:
        doc_hit = bool(cited_docs.intersection(relevant_docs))
    elif not relevant_docs:
        doc_hit = True
    else:
        doc_hit = True

    # Groundedness proxy: answerable cases should cite a relevant doc when listed
    grounded_ok = True
    if expect_citations and relevant_docs:
        grounded_ok = doc_hit
    if question.get('category') == 'no_answer':
        # Must not answer confidently without ticket escalation
        grounded_ok = ticket_created or response.confidence < CONFIDENCE_THRESHOLD

    passed = bool(
        error is None and citation_ok and ticket_ok and tools_ok and grounded_ok
    )

    return {
        'id': question['id'],
        'category': question.get('category'),
        'query': question['query'],
        'passed': passed,
        'error': error,
        'latency_ms': round(latency_ms, 1),
        'expect_citations': expect_citations,
        'expect_ticket_draft': expect_ticket,
        'expect_tools': sorted(expect_tools),
        'has_citations': has_citations,
        'citation_count': len(response.citations),
        'cited_doc_ids': sorted(cited_docs),
        'relevant_doc_hit': doc_hit,
        'ticket_created': ticket_created,
        'ticket_draft_id': response.ticket_draft.draft_id,
        'confidence': response.confidence,
        'tool_calls': tool_calls,
        'tools_ok': tools_ok,
        'ticket_ok': ticket_ok,
        'citation_ok': citation_ok,
        'grounded_ok': grounded_ok,
        'answer_preview': (response.answer or '')[:240],
    }


def _summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(results)
    completed = [r for r in results if r.get('error') is None]
    passed = [r for r in results if r.get('passed')]

    citation_cases = [r for r in completed if r.get('expect_citations')]
    citation_coverage = (
        sum(1 for r in citation_cases if r.get('has_citations')) / len(citation_cases)
        if citation_cases
        else None
    )

    ticket_cases = [r for r in completed if r.get('expect_ticket_draft')]
    ticket_precision = (
        sum(1 for r in ticket_cases if r.get('ticket_created')) / len(ticket_cases)
        if ticket_cases
        else None
    )

    latencies = [r['latency_ms'] for r in completed if r.get('latency_ms') is not None]

    by_category: dict[str, dict[str, Any]] = {}
    for row in results:
        cat = row.get('category') or 'unknown'
        bucket = by_category.setdefault(cat, {'total': 0, 'passed': 0})
        bucket['total'] += 1
        if row.get('passed'):
            bucket['passed'] += 1

    for cat, bucket in by_category.items():
        bucket['pass_rate'] = (
            bucket['passed'] / bucket['total'] if bucket['total'] else 0.0
        )

    return {
        'total_questions': total,
        'completed': len(completed),
        'passed': len(passed),
        'pass_rate': (len(passed) / total) if total else 0.0,
        'citation_coverage': citation_coverage,
        'ticket_creation_recall': ticket_precision,
        'avg_latency_ms': (sum(latencies) / len(latencies)) if latencies else None,
        'p95_latency_ms': (
            sorted(latencies)[max(int(len(latencies) * 0.95) - 1, 0)]
            if latencies
            else None
        ),
        'by_category': by_category,
    }


def run_eval(
    questions_path: Path = QUESTIONS_PATH,
    report_path: Path = REPORT_PATH,
    limit: int | None = None,
    sleep_s: float = 1.0,
) -> dict[str, Any]:
    questions = load_questions(questions_path)
    if limit is not None:
        questions = questions[:limit]

    results: list[dict[str, Any]] = []

    print(f'Running eval on {len(questions)} questions...')

    for index, question in enumerate(questions, start=1):
        qid = question.get('id', f'Q{index}')
        print(f'[{index}/{len(questions)}] {qid}: {question["query"][:70]}...')

        started = time.perf_counter()
        error: str | None = None
        try:
            response = run_support_agent(
                query=question['query'],
                session_id=f'eval-{qid}',
            )
        except Exception as exc:
            latency_ms = (time.perf_counter() - started) * 1000
            error = str(exc)
            print(f'  ERROR: {error}')
            # Minimal failed response for scoring shape
            response = ChatResponse(
                answer='',
                citations=[],
                confidence=0.0,
                next_actions=[],
                session_id=f'eval-{qid}',
                tool_calls=[],
            )
            row = score_case(question, response, latency_ms, error=error)
            results.append(row)
            if sleep_s > 0 and index < len(questions):
                time.sleep(sleep_s)
            continue

        latency_ms = (time.perf_counter() - started) * 1000
        row = score_case(question, response, latency_ms, error=None)
        status = 'PASS' if row['passed'] else 'FAIL'
        print(
            f'  {status} | tools={row["tool_calls"]} | '
            f'citations={row["citation_count"]} | '
            f'ticket={row["ticket_created"]} | '
            f'{row["latency_ms"]:.0f}ms'
        )
        results.append(row)

        if sleep_s > 0 and index < len(questions):
            time.sleep(sleep_s)

    report = {
        'generated_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'questions_path': str(questions_path),
        'summary': _summarize(results),
        'results': results,
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + '\n',
        encoding='utf-8',
    )
    print(f'\nWrote report to {report_path}')
    summary = report['summary']
    print(
        f"pass_rate={summary['pass_rate']:.2%} "
        f"({summary['passed']}/{summary['total_questions']}) | "
        f"citation_coverage={summary['citation_coverage']} | "
        f"ticket_recall={summary['ticket_creation_recall']} | "
        f"avg_latency_ms={summary['avg_latency_ms']}"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        description='Run offline eval suite for the support agent'
    )
    parser.add_argument(
        '--questions',
        type=Path,
        default=QUESTIONS_PATH,
        help='Path to eval questions JSON',
    )
    parser.add_argument(
        '--report',
        type=Path,
        default=REPORT_PATH,
        help='Path to write eval/report.json',
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=None,
        help='Only run the first N questions (useful while debugging quota)',
    )
    parser.add_argument(
        '--sleep',
        type=float,
        default=1.0,
        help='Seconds to sleep between questions (default: 1.0)',
    )
    args = parser.parse_args()
    run_eval(
        questions_path=args.questions,
        report_path=args.report,
        limit=args.limit,
        sleep_s=args.sleep,
    )


if __name__ == '__main__':
    main()
