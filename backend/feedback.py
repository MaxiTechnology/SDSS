"""Private submissions and the system administrator review queue."""
from contextlib import contextmanager
from datetime import datetime
import re
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator

import auth
import database

router = APIRouter()
Category = Literal['Suggestion', 'Bug Report', 'Question', 'Feature Request', 'General Feedback']
Status = Literal['New', 'Under Review', 'Resolved', 'Closed']


class Submission(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    request_id: UUID
    category: Category
    subject: str = Field(min_length=3, max_length=120)
    message: str = Field(min_length=10, max_length=4000)
    rating: StrictInt | None = Field(default=None, ge=1, le=5)

    @field_validator('subject', 'message')
    @classmethod
    def plain_text(cls, value, info):
        if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', value):
            raise ValueError('Unsupported control character.')
        if info.field_name == 'subject' and any(ch in value for ch in '\r\n\t'):
            raise ValueError('Use a single line.')
        return value


class Review(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Status
    expected_updated_at: datetime


@contextmanager
def connection(*, management=False):
    user = auth.actor()
    if management and user['role'] != 'administrator':
        raise HTTPException(403, 'System administrator access required.')
    with database.connect() as c:
        c.execute("SELECT set_config('sdss.feedback_actor', %s, true)", (str(user['id']),))
        yield c


@router.post('/api/feedback', status_code=201)
def submit(data: Submission):
    user = auth.actor()
    values = (data.category, data.subject, data.message, data.rating)
    with connection() as c:
        # Serialize retries and the rolling per-sender quota, including concurrent tabs.
        c.execute('SELECT id FROM auth_users WHERE id=%s FOR UPDATE', (user['id'],))
        previous = c.execute("""SELECT id,category,subject,message,rating FROM feedback
            WHERE workspace_id=%s AND user_id=%s AND request_id=%s""",
            (user['workspace_id'], user['id'], data.request_id)).fetchone()
        if previous:
            if tuple(previous[k] for k in ('category','subject','message','rating')) != values:
                raise HTTPException(409, 'This reference was already used. Start a new submission.')
            return {'id': previous['id']}
        count = c.execute("""SELECT count(*) AS total FROM feedback
            WHERE workspace_id=%s AND user_id=%s AND created_at >= now() - interval '10 minutes'""",
            (user['workspace_id'], user['id'])).fetchone()['total']
        if count >= 5:
            raise HTTPException(429, 'Please wait ten minutes before sending more feedback.',
                                headers={'Retry-After': '600'})
        return c.execute("""INSERT INTO feedback
            (workspace_id,user_id,request_id,category,subject,message,rating)
            VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (user['workspace_id'], user['id'], data.request_id, *values)).fetchone()


@router.get('/api/admin/feedback')
def inbox(q: str = Query('', max_length=120), category: Category | None = None,
          status: Status | None = None, page: int = Query(1, ge=1, le=1000000)):
    size = 10
    if '\x00' in q:
        raise HTTPException(422, 'Invalid search text.')
    # Only fixed predicates enter the statement. Search characters are literal.
    predicates, params = [], []
    if q.strip():
        predicates.append("""strpos(lower(concat_ws(' ',f.id::text,f.subject,f.message,u.username)),
                            lower(%s)) > 0""")
        params.append(q.strip())
    for col, value in [('category', category), ('status', status)]:
        if value:
            predicates.append('f.' + col + ' = %s')
            params.append(value)
    source = ' FROM feedback f JOIN auth_users u ON u.id=f.user_id'
    if predicates:
        source += ' WHERE ' + ' AND '.join(predicates)
    with connection(management=True) as c:
        summary = c.execute("""SELECT count(*) AS total,
            count(*) FILTER (WHERE status='New') AS new,
            count(*) FILTER (WHERE reviewed_at IS NOT NULL) AS reviewed,
            count(*) FILTER (WHERE status='Resolved') AS resolved,
            round(avg(rating), 1) AS average, count(rating) AS rated FROM feedback""").fetchone()
        count = c.execute('SELECT count(*) AS n' + source, params).fetchone()['n']
        items = c.execute("""SELECT f.id,f.subject,f.category,f.status,f.rating,
            f.created_at,u.username""" + source +
            ' ORDER BY f.created_at DESC,f.id DESC LIMIT %s OFFSET %s',
            [*params, size, (page-1)*size]).fetchall()
        return dict(summary=summary, count=count, page=page, size=size, items=items)


@router.get('/api/admin/feedback/{feedback_id}')
def detail(feedback_id: UUID):
    with connection(management=True) as c:
        row = c.execute("""SELECT f.id,f.workspace_id,f.category,f.subject,f.message,f.rating,
            f.status,f.created_at,f.updated_at,f.reviewed_at,u.username,r.username AS reviewer
            FROM feedback f JOIN auth_users u ON u.id=f.user_id
            LEFT JOIN auth_users r ON r.id=f.reviewed_by WHERE f.id=%s""", (feedback_id,)).fetchone()
        if not row:
            raise HTTPException(404, 'Feedback not found.')
        return row


@router.patch('/api/admin/feedback/{feedback_id}')
def review(feedback_id: UUID, data: Review):
    with connection(management=True) as c:
        row = c.execute('SELECT updated_at,status FROM feedback WHERE id=%s FOR UPDATE',
                        (feedback_id,)).fetchone()
        if not row:
            raise HTTPException(404, 'Feedback not found.')
        if row['updated_at'] != data.expected_updated_at:
            raise HTTPException(409, 'This submission changed. Reopen it before reviewing.')
        if row['status'] != data.status:
            c.execute("""UPDATE feedback SET status=%s, reviewed_by=%s,
                reviewed_at=statement_timestamp(), updated_at=statement_timestamp() WHERE id=%s""",
                (data.status, auth.actor_id(), feedback_id))
        return {'id': feedback_id, 'status': data.status}
