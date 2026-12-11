"""Authenticated search across the existing shared procurement workspace."""
from fastapi import APIRouter, HTTPException, Query

import auth
import database

router = APIRouter()

# References use the same minimum six-digit format as the project pages.
REFERENCE = "'PRJ-' || lpad(p.project_number::text, greatest(6, length(p.project_number::text)), '0')"


def priority(fields):
    exact = ' OR '.join(f'lower({field}) = %(term)s' for field in fields)
    prefix = ' OR '.join(f'strpos(lower({field}), %(term)s) = 1' for field in fields)
    return f'CASE WHEN {exact} THEN 0 WHEN {prefix} THEN 1 ELSE 2 END'


@router.get('/api/search')
def search(q: str = Query(max_length=100)):
    auth.actor()
    term = q.strip().lower()
    if len(term) < 2:
        raise HTTPException(422, 'Enter at least two characters.')

    reference = REFERENCE
    queries = {
        'projects': f"""
            SELECT p.name, {reference} AS reference, p.id AS project_id, p.id AS record_id,
                {priority(('p.name', reference, 'p.description'))} AS priority
            FROM purchasing_projects p
            WHERE strpos(lower(p.name), %(term)s) > 0 OR strpos(lower({reference}), %(term)s) > 0
               OR strpos(lower(p.description), %(term)s) > 0
        """,
        'suppliers': f"""
            SELECT s.name, {reference} AS reference, p.name AS project_name, p.id AS project_id, s.id AS record_id,
                {priority(('s.name', 's.id::text', 'p.name'))} AS priority
            FROM project_suppliers s JOIN purchasing_projects p ON p.id = s.project_id
            WHERE strpos(lower(s.name), %(term)s) > 0 OR strpos(lower(s.id::text), %(term)s) > 0
               OR strpos(lower(p.name), %(term)s) > 0
        """,
        'evaluations': f"""
            SELECT p.name, {reference} AS reference, p.id AS project_id, r.id AS record_id,
                {priority(('p.name', reference, 'r.id::text'))} AS priority
            FROM purchasing_projects p JOIN LATERAL (
                SELECT id FROM ranking_runs WHERE project_id = p.id ORDER BY created_at DESC, id DESC LIMIT 1
            ) r ON true
            WHERE strpos(lower(p.name), %(term)s) > 0 OR strpos(lower({reference}), %(term)s) > 0
               OR strpos(lower(r.id::text), %(term)s) > 0
        """,
        'reports': f"""
            SELECT 'Decision report v' || d.version AS name, {reference} AS reference,
                p.name AS project_name, p.id AS project_id, d.id AS record_id,
                {priority(("'Decision report v' || d.version", 'p.name', reference, 'd.id::text'))} AS priority
            FROM project_decisions d JOIN purchasing_projects p ON p.id = d.project_id
            WHERE strpos(lower('Decision report v' || d.version), %(term)s) > 0
               OR strpos(lower(p.name), %(term)s) > 0 OR strpos(lower({reference}), %(term)s) > 0
               OR strpos(lower(d.id::text), %(term)s) > 0
        """,
    }
    results = {}
    with database.connect() as connection:
        for category, query in queries.items():
            rows = connection.execute(
                'SELECT * FROM (' + query + ') matches ORDER BY priority, lower(name), project_id, record_id LIMIT 5',
                {'term': term},
            ).fetchall()
            results[category] = [
                {key: str(value) if key in ('project_id', 'record_id') else value
                 for key, value in row.items() if key != 'priority'}
                for row in rows
            ]
    return results
