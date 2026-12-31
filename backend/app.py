import logging
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Response, Request, Query, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator, model_validator
import database
import psycopg
import auth
import billing
import feedback
import project_read
import user_profile
import global_search
from workflow import Currency, same_instant

from contextlib import asynccontextmanager, contextmanager
from starlette.concurrency import run_in_threadpool

@asynccontextmanager
async def lifespan(application):
    await run_in_threadpool(database.open_pool)
    try:
        yield
    finally:
        await run_in_threadpool(database.close_pool)

app = FastAPI(title="SSDSS API",dependencies=[Depends(auth.authorize)],lifespan=lifespan)
app.include_router(auth.router)
app.include_router(billing.router)
app.include_router(feedback.router)
app.include_router(user_profile.router)
app.include_router(global_search.router)

from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
@app.exception_handler(RequestValidationError)
async def safe_validation(request,error):
    if request.url.path.startswith(('/api/feedback','/api/admin/feedback')):
        return JSONResponse(status_code=422,content={'detail':'Check the feedback fields, lengths and rating.'})
    if request.url.path.startswith(('/api/auth/','/api/billing/members')):
        return JSONResponse(status_code=422,content={'detail':'Check the account fields. Passwords must be 15–128 characters when creating or changing them.'})
    if request.url.path.startswith('/api/profile'):
        return JSONResponse(status_code=422,content={'detail':'Check the profile fields and try again.'})
    return await request_validation_exception_handler(request,error)

@app.middleware('http')
async def private_api_responses(request,call_next):
    response=await call_next(request)
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control']='no-store'
        response.headers['X-Content-Type-Options']='nosniff'
    return response



@app.get("/api/health")
def health():
    return {"status": "ok", "service": "SSDSS API"}


@app.exception_handler(psycopg.Error)
@app.exception_handler(OSError)
def database_unavailable(request, error):
    return JSONResponse(status_code=503, content={"detail": "Project storage is unavailable. Please try again. Your form has been kept."})


class ProjectFields(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    category: str = Field(default="", max_length=100)
    currency: Currency
    estimated_budget: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2)
    target_date: date | None = None
    description: str = Field(default="", max_length=5000)

    @field_validator("name", "category", "description", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class ProjectInput(ProjectFields):
    id: UUID


class ProjectUpdate(ProjectFields):
    expected_updated_at: datetime


def serialize(row):
    return {
        "id": str(row["id"]), "reference": f'PRJ-{row["project_number"]:06d}',
        "name": row["name"], "category": row["category"], "currency": row["currency"],
        "estimated_budget": str(row["estimated_budget"]) if row["estimated_budget"] is not None else None,
        "target_date": row["target_date"].isoformat() if row["target_date"] else None,
        "description": row["description"], "status": row["status"],
        "supplier_count": row.get("supplier_count", 0),
        "created_at": row["created_at"].isoformat(), "updated_at": row["updated_at"].isoformat(),
    }


@app.get("/api/projects")
def projects():
    from workflow import load_projects
    with database.connect() as connection:
        return load_projects(connection,serialize,eligibility_supplier,matrix_errors)


@app.get("/api/projects/{project_id}")
def project(project_id: UUID):
    with database.connect() as connection:
        row = connection.execute("SELECT * FROM purchasing_projects WHERE id = %s", (project_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Project not found.")
    return serialize(row)


@app.post("/api/projects", status_code=201)
def create_project(payload: ProjectInput, response: Response):
    values = payload.model_dump()
    with database.connect() as connection:
        billing.check_capacity(connection, payload.id)
        row = connection.execute("""
            INSERT INTO purchasing_projects(id, name, category, currency, estimated_budget, target_date, description)
            VALUES (%(id)s, %(name)s, %(category)s, %(currency)s, %(estimated_budget)s, %(target_date)s, %(description)s)
            ON CONFLICT (id) DO NOTHING RETURNING *
        """, values).fetchone()
        if not row:
            row = connection.execute("SELECT * FROM purchasing_projects WHERE id = %s", (payload.id,)).fetchone()
            if not row or any(row[key] != value for key, value in values.items()):
                raise HTTPException(409, "This save was already completed with different details. Reopen the saved project from the list.")
            response.status_code = 200
    return serialize(row)


@app.put("/api/projects/{project_id}")
def update_project(project_id: UUID, payload: ProjectUpdate):
    values = payload.model_dump(exclude={"expected_updated_at"})
    with database.connect() as connection:
        row = connection.execute("SELECT * FROM purchasing_projects WHERE id = %s FOR UPDATE", (project_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Project not found.")
        if not same_instant(row["updated_at"], payload.expected_updated_at):
            if all(row[key] == value for key, value in values.items()):
                return serialize(row)
            raise HTTPException(409, "This project changed since you opened it. Your entries are kept. Cancel editing and reopen the project before trying again.")
        row = connection.execute("""
            UPDATE purchasing_projects SET name=%(name)s, category=%(category)s,
            currency=%(currency)s, estimated_budget=%(estimated_budget)s,
            target_date=%(target_date)s, description=%(description)s,
            updated_at=clock_timestamp() WHERE id=%(id)s RETURNING *
        """, {**values, "id": project_id}).fetchone()
    return serialize(row)


class SupplierFields(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    location: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=5000)

    @field_validator("name", "location", "description", mode="before")
    @classmethod
    def trim_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class SupplierInput(SupplierFields):
    id: UUID


class SupplierUpdate(SupplierFields):
    expected_updated_at: datetime


def supplier_json(row):
    return {**{key: str(row[key]) for key in ("id", "project_id", "name", "location", "description")},
            "updated_at": row["updated_at"].isoformat()}


def require_project(connection, project_id):
    if not connection.execute("SELECT id FROM purchasing_projects WHERE id=%s FOR UPDATE", (project_id,)).fetchone():
        raise HTTPException(404, "Project not found.")


def touch_project(connection, project_id):
    connection.execute("UPDATE purchasing_projects SET updated_at=clock_timestamp() WHERE id=%s", (project_id,))


@app.get("/api/projects/{project_id}/suppliers")
def suppliers(project_id: UUID):
    with database.connect() as connection:
        require_project(connection, project_id)
        rows = connection.execute("SELECT * FROM project_suppliers WHERE project_id=%s ORDER BY created_at,id", (project_id,)).fetchall()
    return [supplier_json(row) for row in rows]


@app.post("/api/projects/{project_id}/suppliers", status_code=201)
def add_supplier(project_id: UUID, payload: SupplierInput, response: Response):
    with database.connect() as connection:
        require_project(connection, project_id)
        billing.check_capacity(connection, payload.id, project_id)
        values = {**payload.model_dump(), "project_id": project_id}
        row = connection.execute("""INSERT INTO project_suppliers(id,project_id,name,location,description)
            VALUES (%(id)s,%(project_id)s,%(name)s,%(location)s,%(description)s)
            ON CONFLICT(id) DO NOTHING RETURNING *""", values).fetchone()
        if row is None:
            row = connection.execute("SELECT * FROM project_suppliers WHERE id=%s AND project_id=%s", (payload.id,project_id)).fetchone()
            if row is None or any(row[key] != value for key,value in values.items()):
                raise HTTPException(409, "This supplier save conflicts with an earlier save. Close and reopen the form.")
            response.status_code=200
        else:
            touch_project(connection,project_id)
    return supplier_json(row)


@app.put("/api/projects/{project_id}/suppliers/{supplier_id}")
def edit_supplier(project_id: UUID, supplier_id: UUID, payload: SupplierUpdate):
    with database.connect() as connection:
        require_project(connection,project_id)
        row=connection.execute("SELECT * FROM project_suppliers WHERE id=%s AND project_id=%s FOR UPDATE", (supplier_id,project_id)).fetchone()
        if row is None:
            raise HTTPException(404,"Supplier not found in this project.")
        values=payload.model_dump(exclude={"expected_updated_at"})
        if not same_instant(row["updated_at"], payload.expected_updated_at):
            if all(row[key]==value for key,value in values.items()):
                return supplier_json(row)
            raise HTTPException(409,"This supplier changed in another window. Your entries are kept. Close the form and refresh before editing again.")
        row=connection.execute("""UPDATE project_suppliers SET name=%(name)s,location=%(location)s,
            description=%(description)s,updated_at=clock_timestamp() WHERE id=%(id)s AND project_id=%(project_id)s RETURNING *""",
            {**values,"id":supplier_id,"project_id":project_id}).fetchone()
        touch_project(connection,project_id)
    return supplier_json(row)


@app.delete("/api/projects/{project_id}/suppliers/{supplier_id}", status_code=204)
def remove_supplier(project_id: UUID, supplier_id: UUID, expected_updated_at: datetime):
    with database.connect() as connection:
        require_project(connection,project_id)
        row=connection.execute("SELECT * FROM project_suppliers WHERE id=%s AND project_id=%s FOR UPDATE",(supplier_id,project_id)).fetchone()
        if row is None:
            return Response(status_code=204)
        if not same_instant(row["updated_at"], expected_updated_at):
            raise HTTPException(409,"This supplier changed in another window. Refresh before removing it.")
        connection.execute("UPDATE supplier_evidence SET archived_at=clock_timestamp() WHERE supplier_id=%s AND project_id=%s AND archived_at IS NULL",(supplier_id,project_id))
        connection.execute("DELETE FROM project_suppliers WHERE id=%s AND project_id=%s",(supplier_id,project_id))
        touch_project(connection,project_id)
    return Response(status_code=204)


@app.get("/api/projects/{project_id}/supplier-readiness")
def supplier_readiness(project_id: UUID):
    with database.connect() as connection:
        require_project(connection,project_id)
        count=connection.execute("SELECT count(*) AS total FROM project_suppliers WHERE project_id=%s",(project_id,)).fetchone()["total"]
    if count < 2:
        raise HTTPException(422,"Add at least two suppliers before continuing to Criteria & Weights.")
    return {"ready":True,"supplier_count":count}


class ScoringCriterion(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    name: str = Field(min_length=1, max_length=100)
    unit: str = Field(min_length=1, max_length=40)
    direction: Literal["benefit", "cost"]
    selected: bool = True
    minimum: Decimal | None = Field(default=None, allow_inf_nan=False)
    maximum: Decimal | None = Field(default=None, allow_inf_nan=False)

    @field_validator("name", "unit", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def valid_range(self):
        if self.minimum is not None and self.maximum is not None and self.minimum >= self.maximum:
            raise ValueError("Minimum must be less than maximum.")
        return self


class MandatoryCheck(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    name: str = Field(min_length=1, max_length=100)
    requirement: str = Field(min_length=1, max_length=500)

    @field_validator("name", "requirement", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value


class CriteriaConfiguration(BaseModel):
    criteria: list[ScoringCriterion] = Field(min_length=2, max_length=20)
    mandatory_checks: list[MandatoryCheck] = Field(default_factory=list, max_length=20)
    maximum_price: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2, allow_inf_nan=False)

    @model_validator(mode="after")
    def distinct(self):
        if sum(c.selected for c in self.criteria) < 2:
            raise ValueError("Select at least two scoring criteria.")
        all_items = [*self.criteria, *self.mandatory_checks]
        if len({c.id for c in all_items}) != len(all_items):
            raise ValueError("Criterion and check identifiers must be unique.")
        if len({c.name.casefold() for c in all_items}) != len(all_items):
            raise ValueError("Criterion and check names must be unique.")
        return self


class CriteriaSave(CriteriaConfiguration):
    expected_revision: int = Field(ge=0)


def default_criteria(currency):
    definitions = [
        ("price", "Price / Total Purchasing Cost", currency, "cost", "0", None),
        ("quality", "Product or Service Quality", "points / 100", "benefit", "0", "100"),
        ("delivery", "Delivery Time", "days", "cost", "0", None),
        ("reliability", "Supplier Reliability", "points / 5", "benefit", "0", "5"),
        ("warranty", "Warranty", "months", "benefit", "0", None),
    ]
    return {"criteria": [dict(id=i,name=n,unit=u,direction=d,minimum=lo,maximum=hi,selected=True)
            for i,n,u,d,lo,hi in definitions], "mandatory_checks": [], "maximum_price": None}


def criteria_project(connection, project_id):
    require_project(connection, project_id)
    count = connection.execute("SELECT count(*) AS total FROM project_suppliers WHERE project_id=%s", (project_id,)).fetchone()["total"]
    if count < 2:
        raise HTTPException(422, "Add at least two suppliers before configuring criteria.")
    return connection.execute("SELECT currency FROM purchasing_projects WHERE id=%s", (project_id,)).fetchone()


@app.get("/api/projects/{project_id}/criteria")
def get_criteria(project_id: UUID):
    with database.connect() as connection:
        state=project_read.load(connection,project_id,('suppliers','criteria'))
    row=state.criteria(saved=False);currency=state.project['currency']
    return {"configuration":row['configuration'] if row else default_criteria(currency),
            "revision":row['revision'] if row else 0,"currency":currency}


@app.put("/api/projects/{project_id}/criteria")
def save_criteria(project_id: UUID, payload: CriteriaSave):
    from psycopg.types.json import Jsonb
    configuration = payload.model_dump(mode="json", exclude={"expected_revision"})
    with database.connect() as connection:
        project = criteria_project(connection, project_id)
        project_read.require_compatible_price_unit(configuration, project['currency'])
        row = connection.execute("SELECT * FROM project_criteria WHERE project_id=%s FOR UPDATE", (project_id,)).fetchone()
        current = row["revision"] if row else 0
        # Identical retries are safe, including a retry after an uncertain response.
        if row and row["configuration"] == configuration:
            return {"configuration":configuration,"revision":current,"currency":project["currency"]}
        if payload.expected_revision != current:
            raise HTTPException(409, "Criteria changed in another window. Your entries are kept. Reload saved criteria before editing again.")
        connection.execute("""INSERT INTO project_criteria(project_id,configuration,revision)
            VALUES (%s,%s,1) ON CONFLICT(project_id) DO UPDATE SET configuration=EXCLUDED.configuration,
            revision=project_criteria.revision+1,updated_at=clock_timestamp()""", (project_id,Jsonb(configuration)))
        touch_project(connection,project_id)
    return {"configuration":configuration,"revision":current+1,"currency":project["currency"]}


class ManualWeightsSave(BaseModel):
    weights: dict[str, Decimal] = Field(min_length=2, max_length=20)
    criteria_revision: int = Field(gt=0)
    expected_revision: int = Field(ge=0)
    approved: bool = False

    @field_validator("weights")
    @classmethod
    def valid_weights(cls, values):
        if any(not v.is_finite() or v < 0 or v > 100 or v.as_tuple().exponent < -2 for v in values.values()):
            raise ValueError("Weights must be between 0 and 100, with at most two decimal places.")
        return values

    @model_validator(mode="after")
    def approval_total(self):
        if self.approved and sum(self.weights.values()) != Decimal("100"):
            raise ValueError("Approved weights must total exactly 100%.")
        return self


def weighting_criteria(connection, project_id):
    criteria_project(connection, project_id)
    row = connection.execute("SELECT * FROM project_criteria WHERE project_id=%s", (project_id,)).fetchone()
    if not row:
        raise HTTPException(422, "Save your criteria before assigning weights.")
    return row


def weights_json(row, criteria):
    selected = [c for c in criteria["configuration"]["criteria"] if c["selected"]]
    current = bool(row and row["criteria_revision"] == criteria["revision"])
    return {"criteria": selected, "criteria_revision": criteria["revision"],
            "weights": row["weights"] if current else {c["id"]: "0" for c in selected},
            "revision": row["revision"] if row else 0, "approved": bool(current and row["approved"] and row.get("method", "manual") == "manual"),
            "method": row.get("method", "manual") if row else "manual",
            "needs_review": bool(row and not current)}


@app.get("/api/projects/{project_id}/weights/manual")
def get_manual_weights(project_id: UUID):
    with database.connect() as connection:
        state=project_read.load(connection,project_id,('suppliers','criteria','weights'))
    return weights_json(state.get('weights'),state.criteria())


class CheckReview(BaseModel):
    status: Literal['pending', 'passed', 'failed'] = 'pending'
    notes: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def require_notes(self):
        self.notes = self.notes.strip()
        if self.status != 'pending' and not self.notes:
            raise ValueError('Record what you reviewed before passing or failing a check.')
        return self


class EligibilityReviewSave(BaseModel):
    evidence_revision: int = Field(default=0,ge=0)
    currency: Currency
    checks: dict[str, CheckReview] = Field(default_factory=dict, max_length=20)
    total_price: Decimal | None = Field(default=None, ge=0, max_digits=16, decimal_places=2, allow_inf_nan=False)
    criteria_revision: int = Field(gt=0)
    supplier_updated_at: datetime
    expected_revision: int = Field(ge=0)


def eligibility_context(connection, project_id):
    criteria = weighting_criteria(connection, project_id)
    criteria['currency'] = connection.execute('SELECT currency FROM purchasing_projects WHERE id=%s', (project_id,)).fetchone()['currency']
    project_read.require_compatible_price_unit(criteria['configuration'], criteria['currency'])
    weights = connection.execute('SELECT * FROM project_weights WHERE project_id=%s', (project_id,)).fetchone()
    if not weights or not weights['approved'] or weights['criteria_revision'] != criteria['revision']:
        raise HTTPException(422, 'Approve weights for the current criteria before reviewing eligibility.')
    if weights['method']=='ai':
        import ai_weighting
        category=connection.execute('SELECT category FROM purchasing_projects WHERE id=%s',(project_id,)).fetchone()['category']
        selected=[c for c in criteria['configuration']['criteria'] if c['selected']]
        if weights['provenance'].get('context')!=ai_weighting.fingerprint(ai_weighting.input_context(category,selected),criteria['revision']):
            raise HTTPException(422,'AI context changed. Request and approve current AI weights or switch to Manual/AHP weighting.')

    return criteria


def eligibility_supplier(supplier, review, criteria):
    configuration = criteria['configuration']
    current = bool(review and review['criteria_revision'] == criteria['revision'] and same_instant(review['supplier_updated_at'], supplier['updated_at']) and review.get('evidence_revision',0) == supplier.get('evidence_revision',0) and review['determinations'].get('currency') == criteria['currency'])
    stored = review['determinations'] if current else {}
    checks = {c['id']: stored.get('checks', {}).get(c['id'], {'status':'pending','notes':''}) for c in configuration['mandatory_checks']}
    statuses = [c['status'] for c in checks.values()]
    price = stored.get('total_price')
    price_status = None
    if configuration['maximum_price'] is not None:
        price_status = 'pending' if price is None else 'passed' if Decimal(price) <= Decimal(configuration['maximum_price']) else 'failed'
        statuses.append(price_status)
    status = 'ineligible' if 'failed' in statuses else 'pending' if 'pending' in statuses else 'eligible'
    return {**supplier_json(supplier), 'checks':checks, 'total_price':price, 'price_status':price_status,
            'eligibility':status, 'revision':review['revision'] if review else 0,
            'evidence_revision':supplier.get('evidence_revision',0), 'evidence_files':stored.get('evidence_files',[]),
            'needs_review':bool(review and not current), 'reviewer':review['reviewer'] if current else None,
            'reviewed_at':review['updated_at'].isoformat() if current else None}


@app.get('/api/projects/{project_id}/eligibility')
def get_eligibility(project_id: UUID):
    with database.connect() as connection:
        state=project_read.load(connection,project_id,('suppliers','criteria','weights','reviews'))
    criteria=state.eligibility();rows=state.eligibility_rows(eligibility_supplier,criteria)
    eligible=sum(s['eligibility']=='eligible' for s in rows)
    return {'weight_method':state.get('weights')['method'],'suppliers':rows,
            'mandatory_checks':criteria['configuration']['mandatory_checks'],
            'maximum_price':criteria['configuration']['maximum_price'],'currency':state.project['currency'],
            'criteria_revision':criteria['revision'],'eligible_count':eligible,'ready':eligible>=2}


@app.put('/api/projects/{project_id}/eligibility/{supplier_id}')
def save_eligibility(project_id: UUID, supplier_id: UUID, payload: EligibilityReviewSave):
    from psycopg.types.json import Jsonb
    with database.connect() as connection:
        criteria = eligibility_context(connection, project_id)
        supplier = connection.execute('SELECT * FROM project_suppliers WHERE id=%s AND project_id=%s', (supplier_id,project_id)).fetchone()
        if not supplier:
            raise HTTPException(404, 'Supplier not found in this project.')
        if payload.criteria_revision != criteria['revision'] or not same_instant(payload.supplier_updated_at, supplier['updated_at']) or payload.currency != criteria['currency'] or payload.evidence_revision != supplier.get('evidence_revision',0):
            raise HTTPException(409, 'Supplier, criteria or evidence changed. Cancel and refresh the review. Your entries are kept.')
        if set(payload.checks) != {c['id'] for c in criteria['configuration']['mandatory_checks']}:
            raise HTTPException(422, 'Review exactly the configured mandatory checks.')
        if criteria['configuration']['maximum_price'] is None and payload.total_price is not None:
            raise HTTPException(422, 'No mandatory price limit is configured.')
        determinations = payload.model_dump(mode='json', include={'checks','total_price','currency'})
        from evidence import metadata,COLUMNS
        files=connection.execute(f'SELECT {COLUMNS} FROM supplier_evidence WHERE project_id=%s AND supplier_id=%s AND archived_at IS NULL ORDER BY created_at,id',(project_id,supplier_id)).fetchall()
        if files:determinations['evidence_files']=[metadata(f) for f in files]
        review = connection.execute('SELECT * FROM supplier_reviews WHERE supplier_id=%s FOR UPDATE', (supplier_id,)).fetchone()
        if review and review['criteria_revision'] == payload.criteria_revision and same_instant(review['supplier_updated_at'], supplier['updated_at']) and review.get('evidence_revision',0) == supplier.get('evidence_revision',0) and review['determinations'] == determinations and str(review.get('reviewer_id'))==str(auth.actor_id()):
            return eligibility_supplier(supplier, review, criteria)
        if payload.expected_revision != (review['revision'] if review else 0):
            raise HTTPException(409, 'Review changed in another window. Reload before saving. Your entries are kept.')
        review = connection.execute('''INSERT INTO supplier_reviews(supplier_id,determinations,criteria_revision,supplier_updated_at,evidence_revision,revision,reviewer,reviewer_id)
            VALUES (%s,%s,%s,%s,%s,1,%s,%s) ON CONFLICT(supplier_id) DO UPDATE SET determinations=EXCLUDED.determinations,
            criteria_revision=EXCLUDED.criteria_revision,supplier_updated_at=EXCLUDED.supplier_updated_at,evidence_revision=EXCLUDED.evidence_revision,
            reviewer=EXCLUDED.reviewer,reviewer_id=EXCLUDED.reviewer_id,revision=supplier_reviews.revision+1,updated_at=clock_timestamp() RETURNING *''',
            (supplier_id,Jsonb(determinations),payload.criteria_revision,supplier['updated_at'],payload.evidence_revision,auth.actor_label(),auth.actor_id())).fetchone()
        touch_project(connection, project_id)
    return eligibility_supplier(supplier, review, criteria)


@app.put("/api/projects/{project_id}/weights/manual")
def save_manual_weights(project_id: UUID, payload: ManualWeightsSave):
    from psycopg.types.json import Jsonb
    with database.connect() as connection:
        criteria = weighting_criteria(connection, project_id)
        ids = {c["id"] for c in criteria["configuration"]["criteria"] if c["selected"]}
        if payload.criteria_revision != criteria["revision"]:
            raise HTTPException(409, "Criteria changed. Reload weights and review the selected criteria before saving.")
        if set(payload.weights) != ids:
            raise HTTPException(422, "Assign one weight to every selected scoring criterion, and no weights to mandatory checks.")
        values = {k: format(v, ".2f") for k, v in payload.weights.items()}
        row = connection.execute("SELECT * FROM project_weights WHERE project_id=%s FOR UPDATE", (project_id,)).fetchone()
        revision = row["revision"] if row else 0
        if row and row.get("method", "manual") == "manual" and row["weights"] == values and row["approved"] == payload.approved and row["criteria_revision"] == payload.criteria_revision:
            return weights_json(row, criteria)
        if payload.expected_revision != revision:
            raise HTTPException(409, "Weights changed in another window. Your entries are kept. Reload saved weights before editing again.")
        row = connection.execute("""INSERT INTO project_weights(project_id,weights,criteria_revision,revision,approved,provenance)
            VALUES (%s,%s,%s,1,%s,%s) ON CONFLICT(project_id) DO UPDATE SET weights=EXCLUDED.weights,
            criteria_revision=EXCLUDED.criteria_revision,revision=project_weights.revision+1,
            approved=EXCLUDED.approved,method='manual',provenance=EXCLUDED.provenance,updated_at=clock_timestamp() RETURNING *""",
            (project_id,Jsonb(values),payload.criteria_revision,payload.approved,Jsonb({'reviewer':auth.actor_label(),'reviewer_id':auth.actor_id(),'reviewed_at':datetime.now(timezone.utc).isoformat()} if payload.approved else {}))).fetchone()
        touch_project(connection, project_id)
    return weights_json(row, criteria)


class MatrixSave(BaseModel):
    entries: dict[str, dict[str, Decimal | None]] = Field(max_length=1000)
    context: str = Field(min_length=64, max_length=64)
    expected_revision: int = Field(ge=0)


def matrix_context(connection, project_id):
    criteria = eligibility_context(connection, project_id)
    suppliers = connection.execute('SELECT * FROM project_suppliers WHERE project_id=%s ORDER BY created_at,id', (project_id,)).fetchall()
    reviews = {r['supplier_id']:r for r in connection.execute('SELECT r.* FROM supplier_reviews r JOIN project_suppliers s ON s.id=r.supplier_id WHERE s.project_id=%s', (project_id,)).fetchall()}
    eligible = [eligibility_supplier(s, reviews.get(s['id']), criteria) for s in suppliers]
    eligible = [s for s in eligible if s['eligibility'] == 'eligible']
    if len(eligible) < 2:
        raise HTTPException(422, 'At least two eligible suppliers are required for the evaluation matrix.')
    weights = connection.execute('SELECT * FROM project_weights WHERE project_id=%s', (project_id,)).fetchone()
    from workflow import matrix_token
    matrix = connection.execute('SELECT context FROM project_matrix WHERE project_id=%s', (project_id,)).fetchone()
    token = matrix_token(criteria,weights,eligible,matrix and matrix['context'])
    selected = [c for c in criteria['configuration']['criteria'] if c['selected']]
    return criteria, eligible, selected, token


def matrix_errors(entries, suppliers, criteria, maximum_price, currency):
    errors = {}
    for supplier in suppliers:
        sid = supplier['id']
        for criterion in criteria:
            cid = criterion['id']; value = entries.get(sid, {}).get(cid)
            message = None
            if value is None: message = 'Enter a value.'
            else:
                value = Decimal(str(value))
                if not value.is_finite() or abs(value) > Decimal('99999999999999.99') or value.as_tuple().exponent < -4:
                    message = 'Use a finite number with at most four decimal places.'
                elif criterion.get('minimum') is not None and value < Decimal(str(criterion['minimum'])): message = 'Below the configured minimum.'
                elif criterion.get('maximum') is not None and value > Decimal(str(criterion['maximum'])): message = 'Above the configured maximum.'
                elif (maximum_price is not None and cid == 'price' and criterion['unit'].strip().upper() == currency
                      and (value > Decimal(str(maximum_price)) or value != Decimal(str(supplier['total_price'])))):
                    message = 'Price must match the total price in the eligibility review.'
            if message: errors.setdefault(sid, {})[cid] = message
    return errors


def matrix_recovery(row, criteria, suppliers, selected):
    """Offer old values as an explicit draft, never as a current saved matrix."""
    blank={s['id']:{c['id']:None for c in selected} for s in suppliers}
    basis=row.get('input_basis') if row else None
    if not basis or basis.get('currency')!=criteria['currency']:
        return {'entries':blank,'count':0,'available':False}
    previous={c['id']:c for c in basis['criteria']}
    entries={sid:dict(values) for sid,values in blank.items()}
    for supplier in suppliers:
        for criterion in selected:
            cid=criterion['id'];old=previous.get(cid)
            if (cid == 'price' and not basis.get('price_unit_checked')
                    and criteria['configuration']['maximum_price'] is not None
                    and criterion['unit'].strip().upper() != criteria['currency']):
                continue
            if old and all(old.get(k)==criterion.get(k) for k in ('name','unit','direction')):
                entries[supplier['id']][cid]=row['entries'].get(supplier['id'],{}).get(cid)
    errors=matrix_errors(entries,suppliers,selected,criteria['configuration']['maximum_price'],criteria['currency'])
    for sid,cells in errors.items():
        for cid in cells:entries[sid][cid]=None
    count=sum(value is not None for values in entries.values() for value in values.values())
    return {'entries':entries,'count':count,'available':True}


def matrix_json(row, criteria, suppliers, selected, context):
    current = bool(row and row['context'] == context)
    entries = row['entries'] if current else {s['id']:{c['id']:None for c in selected} for s in suppliers}
    errors = matrix_errors(entries,suppliers,selected,criteria['configuration']['maximum_price'],criteria['currency'])
    return {'entries':entries,'suppliers':[{'id':s['id'],'name':s['name']} for s in suppliers], 'criteria':selected,
            'context':context,'revision':row['revision'] if row else 0,'needs_review':bool(row and not current),
            'errors':errors,'ready':current and not errors,
            'recovery':matrix_recovery(row,criteria,suppliers,selected) if row and not current else None}


@app.get('/api/projects/{project_id}/matrix')
def get_matrix(project_id: UUID):
    with database.connect() as connection:
        state=project_read.load(connection,project_id,project_read.MATRIX_PARTS+('legacy_basis',))
    criteria,suppliers,selected,context=state.matrix_context(eligibility_supplier)
    row=state.get('matrix')
    if row and row['context']!=context and not row.get('input_basis') and state.get('legacy_basis') is not None:
        row={**row,'input_basis':state.get('legacy_basis')}
    return matrix_json(row,criteria,suppliers,selected,context)


@app.put('/api/projects/{project_id}/matrix')
def save_matrix(project_id: UUID, payload: MatrixSave):
    from psycopg.types.json import Jsonb
    with database.connect() as connection:
        criteria,suppliers,selected,context = matrix_context(connection,project_id)
        if context != payload.context: raise HTTPException(409,'Project inputs or eligibility changed. Reload the matrix before saving.')
        if set(payload.entries) != {s['id'] for s in suppliers} or any(set(v) != {c['id'] for c in selected} for v in payload.entries.values()):
            raise HTTPException(422,'Enter values only for current eligible suppliers and selected criteria.')
        errors = matrix_errors(payload.entries,suppliers,selected,criteria['configuration']['maximum_price'],criteria['currency'])
        if any(message != 'Enter a value.' for cells in errors.values() for message in cells.values()):
            raise HTTPException(422,'Correct out-of-range values before saving. Missing values can be saved as a draft.')
        entries = payload.model_dump(mode='json')['entries']
        row = connection.execute('SELECT * FROM project_matrix WHERE project_id=%s FOR UPDATE',(project_id,)).fetchone()
        if row and row['context'] == context and row['entries'] == entries: return matrix_json(row,criteria,suppliers,selected,context)
        if payload.expected_revision != (row['revision'] if row else 0): raise HTTPException(409,'Matrix changed in another window. Reload before saving. Your entries are kept.')
        # A real edit creates a new revision. Unchanged legacy retries returned above.
        from workflow import matrix_token
        weights = connection.execute('SELECT revision FROM project_weights WHERE project_id=%s',(project_id,)).fetchone()
        context = matrix_token(criteria,weights,suppliers)
        basis = {'currency': criteria['currency'], 'criteria': selected, 'price_unit_checked': True}
        row = connection.execute("""INSERT INTO project_matrix(project_id,entries,context,revision,input_basis) VALUES (%s,%s,%s,1,%s)
            ON CONFLICT(project_id) DO UPDATE SET entries=EXCLUDED.entries,context=EXCLUDED.context,input_basis=EXCLUDED.input_basis,
            revision=project_matrix.revision+1,updated_at=clock_timestamp() RETURNING *""",(project_id,Jsonb(entries),context,Jsonb(basis))).fetchone()
        touch_project(connection,project_id)
        return matrix_json(row,criteria,suppliers,selected,context)

class RankingRequest(BaseModel):
    context: str = Field(min_length=64, max_length=64)
    matrix_revision: int = Field(gt=0)


def ranking_json(row, context, revision):
    return {'id':str(row['id']), 'created_at':row['created_at'].isoformat(),
            'stale':row['context'] != context or row['matrix_revision'] != revision,
            'snapshot':row['snapshot']}


@app.post('/api/projects/{project_id}/rankings')
def create_ranking(project_id: UUID, payload: RankingRequest):
    from uuid import uuid4
    from psycopg.types.json import Jsonb
    from topsis import calculate
    with database.connect() as connection:
        criteria,suppliers,selected,context = matrix_context(connection,project_id)
        matrix = connection.execute('SELECT * FROM project_matrix WHERE project_id=%s',(project_id,)).fetchone()
        if not matrix or matrix['context'] != context or payload.context != context or payload.matrix_revision != matrix['revision']:
            raise HTTPException(409,'Matrix or project inputs changed. Reload and save the matrix before calculating.')
        if not matrix_json(matrix,criteria,suppliers,selected,context)['ready']:
            raise HTTPException(422,'Complete and save every matrix value before calculating.')
        row = connection.execute('SELECT * FROM ranking_runs WHERE project_id=%s AND context=%s AND matrix_revision=%s',(project_id,context,matrix['revision'])).fetchone()
        if not row:
            weights = connection.execute('SELECT weights FROM project_weights WHERE project_id=%s',(project_id,)).fetchone()['weights']
            try: result = calculate(matrix['entries'],[{'id':s['id'],'name':s['name']} for s in suppliers],selected,weights)
            except ValueError as error: raise HTTPException(422,str(error)) from None
            snapshot = {'method':'TOPSIS vector normalization v1', 'entries':matrix['entries'], 'suppliers':[{'id':s['id'],'name':s['name']} for s in suppliers],
                        'criteria':selected,'weights':weights,'currency':criteria['currency'],'result':result}
            row = connection.execute('INSERT INTO ranking_runs(id,project_id,context,matrix_revision,snapshot) VALUES (%s,%s,%s,%s,%s) RETURNING *',
                (uuid4(),project_id,context,matrix['revision'],Jsonb(snapshot))).fetchone()
        return ranking_json(row,context,matrix['revision'])


@app.get('/api/projects/{project_id}/rankings')
def get_ranking(project_id: UUID):
    with database.connect() as connection:
        state=project_read.load(connection,project_id,project_read.MATRIX_PARTS+('run',))
    row=state.get('run')
    if not row:raise HTTPException(404,'No rankings yet. Complete the matrix and calculate rankings.')
    try:
        _,_,_,context=state.matrix_context(eligibility_supplier)
        matrix=state.get('matrix');revision=matrix['revision'] if matrix else 0
    except HTTPException:context,revision='',0
    return ranking_json(row,context,revision)


@contextmanager
def ai_reservation(project_id, operation, inputs, request_id=None):
    """Nonblocking transaction locks shared across processes, with no row locks.

    Use a separate short-lived database connection so a slow provider cannot
    exhaust the request pool while quota checks and final writes need a lease.
    """
    import json
    from hashlib import sha256
    scope = ['ssdss-ai', operation, str(database.workspace.get()), str(auth.actor_id()),
             str(project_id), inputs]
    keys = [sha256(json.dumps(scope, sort_keys=True, default=str).encode()).hexdigest()]
    if request_id is not None:
        # Suggestions also have a globally unique primary key. Never reuse
        # another caller's response on a conflicting UUID.
        keys.append('ssdss-ai-request:' + str(request_id))
    with psycopg.connect(**database.settings(), connect_timeout=10) as guard:
        for key in keys:
            if not guard.execute('SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0))',
                                 (key,)).fetchone()[0]:
                if operation == 'explanation':
                    raise HTTPException(409, 'Another recommendation is in progress. Wait for it to finish, then try again.',
                                        headers={'X-SSDSS-Error-Code': 'recommendation_busy'})
                raise HTTPException(409, 'An AI request is already in progress. Wait for it to finish and reload.')
        yield


@app.post('/api/projects/{project_id}/rankings/recommendation')
def generate_ranking_recommendation(project_id: UUID, request: Request):
    from cloudflare_ai import AIConnectionError, Failure
    http_status = provider_code = hint = None
    try:
        return _ranking_recommendation(project_id, request)
    except AIConnectionError as error:
        # Never pass provider text, validation inputs or exception details to logs or clients.
        failure = error.code if isinstance(error.code, Failure) else Failure.UNAVAILABLE
        http_status, provider_code, hint = error.http_status, error.provider_code, error.hint
        message = {
            Failure.REJECTED: 'The AI service rejected this request. Contact your administrator.',
            Failure.AUTH: 'AI access was denied. Contact your administrator.',
            Failure.SERVICE: 'The AI service is temporarily unavailable. Please try again later.',
            Failure.TIMEOUT: 'The AI request timed out. Please try again later.',
            Failure.RATE_LIMIT: 'The AI usage limit was reached. Wait before trying again.',
            Failure.UNAVAILABLE: 'AI recommendations are temporarily unavailable. Please try again later.',
            Failure.EVIDENCE: 'There is insufficient verified evidence. Review the saved evaluation before retrying.',
        }.get(failure, 'The AI recommendation could not be verified. Please try again.')
        code = failure.value
        response = HTTPException(503, message + ' The TOPSIS ranking is unchanged.')
    except HTTPException as error:
        if error.status_code == 429:
            code = 'academic_rate_limit'
        elif error.status_code == 409:
            busy = (error.headers or {}).get('X-SSDSS-Error-Code') == 'recommendation_busy'
            code = 'recommendation_busy' if busy else 'ranking_stale'
        else:
            raise
        response = error

    correlation = uuid4().hex
    logging.getLogger(__name__).warning(
        'recommendation_failed code=%s request=%s http=%s provider_code=%s hint=%s',
        code, correlation, http_status, provider_code, hint,
    )
    response.headers = {**(response.headers or {}), 'X-SSDSS-Request-ID': correlation}
    raise response from None


def _ranking_recommendation(project_id: UUID, request: Request):
    if request.headers.get('x-sdss-ai-consent') != 'cloudflare':
        raise HTTPException(422,'Confirm sharing anonymized ranking data with Cloudflare.')
    if billing.ai_mode() == 'offline':
        raise HTTPException(403,'Ranking explanations require Cloudflare. Restart the presentation in Cloudflare mode.')
    import cloudflare_ai
    import recommendation

    with database.connect() as connection:
        require_project(connection, project_id)
        project = connection.execute(
            'SELECT category,currency FROM purchasing_projects WHERE id=%s',
            (project_id,),
        ).fetchone()
        criteria, suppliers, selected, context = matrix_context(connection, project_id)
        matrix = connection.execute(
            'SELECT * FROM project_matrix WHERE project_id=%s',
            (project_id,),
        ).fetchone()
        row = connection.execute(
            'SELECT * FROM ranking_runs WHERE project_id=%s ORDER BY created_at DESC,id DESC LIMIT 1',
            (project_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, 'No rankings yet. Complete the matrix and calculate rankings.')
        current = ranking_json(row, context, matrix['revision'] if matrix else 0)
        if current['stale']:
            raise HTTPException(409, 'The ranking changed. Calculate current rankings before requesting AI analysis.')
        snapshot = row['snapshot']
        scenario_rows = connection.execute(
            'SELECT snapshot FROM sensitivity_scenarios '
            'WHERE project_id=%s AND baseline_id=%s ORDER BY created_at,id',
            (project_id, row['id']),
        ).fetchall()
        sensitivity_scenarios = [scenario['snapshot'] for scenario in scenario_rows]

    with ai_reservation(project_id, 'explanation', [row['id'], project, sensitivity_scenarios]):
        billing.hosted.reserve_ai()
        ai_result, context_data = recommendation.generate_recommendation(
            project,
            snapshot,
            sensitivity_scenarios,
        )

    # Recheck all ranking inputs after the external provider call.
    with database.connect() as connection:
        latest_context_criteria, latest_suppliers, latest_selected, latest_context = matrix_context(
            connection,
            project_id,
        )
        latest_matrix = connection.execute(
            'SELECT * FROM project_matrix WHERE project_id=%s',
            (project_id,),
        ).fetchone()
        latest_row = connection.execute(
            'SELECT * FROM ranking_runs WHERE project_id=%s ORDER BY created_at DESC,id DESC LIMIT 1',
            (project_id,),
        ).fetchone()
        if (
            not latest_row
            or not latest_matrix
            or latest_row['id'] != row['id']
            or ranking_json(latest_row, latest_context, latest_matrix['revision'])['stale']
        ):
            raise HTTPException(409, 'The ranking changed while AI was responding. Generate the recommendation again.')

    rows = snapshot['result']['rows']
    leaders = [row_data for row_data in rows if row_data['rank'] == 1]
    aliases = context_data['supplier_aliases']
    reference_to_id = {alias: supplier_id for supplier_id, alias in aliases.items()}

    if ai_result.recommendation_type == 'tie':
        if len(leaders) != 1:
            if ai_result.supplier_reference is not None:
                raise HTTPException(422, 'The AI response conflicts with the tied TOPSIS result.')
            recommended_supplier = None
            ranking_position = None
            score = None
        else:
            raise HTTPException(422, 'The AI response conflicts with the TOPSIS ranking.')
    else:
        if len(leaders) != 1:
            raise HTTPException(422, 'A tied TOPSIS result must be described without selecting one supplier.')
        supplier_id = reference_to_id.get(ai_result.supplier_reference)
        if not supplier_id:
            raise HTTPException(422, 'The AI response referenced an unknown supplier.')
        recommended_row = next((row_data for row_data in rows if row_data['id'] == supplier_id), None)
        if not recommended_row or recommended_row['rank'] != 1:
            raise HTTPException(422, 'The AI response did not recommend the highest-ranked supplier.')
        recommended_supplier = next(
            (supplier for supplier in snapshot['suppliers'] if supplier['id'] == supplier_id),
            None,
        )
        ranking_position = recommended_row['rank']
        score = recommended_row['score']

    next_rows = [row_data for row_data in rows if row_data['rank'] != 1]
    next_row = sorted(next_rows, key=lambda row_data: (-Decimal(str(row_data['score'])), row_data['id']))[0] if next_rows else None
    comparison_supplier = None
    comparison_score = None
    if next_row:
        comparison_supplier = next(
            (supplier['name'] for supplier in snapshot['suppliers'] if supplier['id'] == next_row['id']),
            None,
        )
        comparison_score = next_row['score']

    return {
        'ranking_id': str(row['id']),
        'ranking_stale': False,
        'provider': 'Cloudflare Workers AI',
        'model': cloudflare_ai.MODEL,
        'recommendation_type': ai_result.recommendation_type,
        'recommended_supplier': recommended_supplier['name'] if recommended_supplier else None,
        'ranking_position': ranking_position,
        'topsis_score': score,
        'next_best_supplier': comparison_supplier,
        'next_best_score': comparison_score,
        'key_reasons': ai_result.key_reasons,
        'supplier_comparison': ai_result.supplier_comparison,
        'decision': ai_result.decision,
    }


class SensitivityRequest(BaseModel):
    baseline_id: UUID
    weights: dict[str, Decimal] = Field(min_length=2, max_length=20)

    @field_validator('weights')
    @classmethod
    def valid_weights(cls, values):
        ManualWeightsSave.valid_weights(values)
        if sum(values.values()) != Decimal('100'):
            raise ValueError('Scenario weights must total exactly 100%.')
        return values


def sensitivity_result(connection,project_id,payload):
    from topsis import calculate
    _,_,_,context = matrix_context(connection,project_id)
    matrix = connection.execute('SELECT revision FROM project_matrix WHERE project_id=%s',(project_id,)).fetchone()
    row = connection.execute('SELECT * FROM ranking_runs WHERE project_id=%s ORDER BY created_at DESC,id DESC LIMIT 1',(project_id,)).fetchone()
    if not row or row['id'] != payload.baseline_id or not matrix or ranking_json(row,context,matrix['revision'])['stale']:
        raise HTTPException(409,'The baseline changed. Calculate current rankings before running a scenario.')
    snapshot = row['snapshot']
    if set(payload.weights) != {c['id'] for c in snapshot['criteria']}:
        raise HTTPException(422,'Use exactly the baseline scoring criteria.')
    try:
        result = calculate(snapshot['entries'],snapshot['suppliers'],snapshot['criteria'],payload.weights)
    except ValueError as error:
        raise HTTPException(422,str(error)) from None
    return {'baseline_id':str(row['id']), 'weights':{k:str(v) for k,v in payload.weights.items()}, 'result':result}

@app.post('/api/projects/{project_id}/sensitivity')
def simulate_sensitivity(project_id: UUID, payload: SensitivityRequest):
    with database.connect() as connection:
        return sensitivity_result(connection,project_id,payload)


class ScenarioSave(SensitivityRequest):
    id: UUID
    name: str = Field(min_length=1,max_length=120)
    notes: str = Field(default='',max_length=2000)

    @field_validator('name','notes',mode='before')
    @classmethod
    def trim_text(cls,value):
        return value.strip() if isinstance(value,str) else value


def scenario_json(row):
    return {'id':str(row['id']),'baseline_id':str(row['baseline_id']),
            'created_at':row['created_at'].isoformat(),**row['snapshot']}


@app.get('/api/projects/{project_id}/sensitivity/scenarios')
def get_scenarios(project_id:UUID,baseline_id:UUID):
    with database.connect() as connection:
        require_project(connection,project_id)
        rows=connection.execute('SELECT * FROM sensitivity_scenarios WHERE project_id=%s AND baseline_id=%s ORDER BY created_at,id',(project_id,baseline_id)).fetchall()
        return {'scenarios':[scenario_json(row) for row in rows]}


@app.post('/api/projects/{project_id}/sensitivity/scenarios')
def save_scenario(project_id:UUID,payload:ScenarioSave):
    from psycopg.types.json import Jsonb
    request=payload.model_dump(mode='json')
    with database.connect() as connection:
        require_project(connection,project_id)
        old=connection.execute('SELECT * FROM sensitivity_scenarios WHERE id=%s',(payload.id,)).fetchone()
        if old:
            if old['project_id']!=project_id or old['request']!=request:
                raise HTTPException(409,'This scenario identifier was already used. Reload before saving another scenario.')
            return scenario_json(old)
        result=sensitivity_result(connection,project_id,payload)
        count=connection.execute('SELECT count(*) AS total FROM sensitivity_scenarios WHERE project_id=%s AND baseline_id=%s',(project_id,payload.baseline_id)).fetchone()['total']
        if count>=20:raise HTTPException(422,'Up to 20 scenarios can be saved for one baseline ranking.')
        snapshot={**result,'name':payload.name,'notes':payload.notes,'actor':auth.actor_label(),'actor_id':auth.actor_id()}
        row=connection.execute('INSERT INTO sensitivity_scenarios(id,project_id,baseline_id,request,snapshot) VALUES (%s,%s,%s,%s,%s) RETURNING *',(payload.id,project_id,payload.baseline_id,Jsonb(request),Jsonb(snapshot))).fetchone()
        return scenario_json(row)


class DecisionRequest(BaseModel):
    id: UUID
    ranking_id: UUID
    expected_version: int = Field(ge=0)
    action: Literal['approve', 'alternative', 'defer']
    supplier_id: UUID | None = None
    reason: str = Field(default='', max_length=5000)
    revision_reason: str = Field(default='', max_length=5000)
    confirmed: Literal[True]

    @field_validator('reason', 'revision_reason', mode='before')
    @classmethod
    def trim_reason(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode='after')
    def validate_decision(self):
        if self.action == 'defer' and self.supplier_id is not None:
            raise ValueError('Deferral must not award a supplier.')
        if self.action != 'defer' and self.supplier_id is None:
            raise ValueError('Choose an eligible supplier.')
        if self.action != 'approve' and not self.reason:
            raise ValueError('Explain the alternative selection or deferral.')
        if self.expected_version and not self.revision_reason:
            raise ValueError('Explain why the confirmed decision is being revised.')
        return self


def decision_current(connection, project_id, ranking_id):
    try:
        _, _, _, context = matrix_context(connection, project_id)
    except HTTPException:
        return False
    matrix = connection.execute('SELECT revision FROM project_matrix WHERE project_id=%s', (project_id,)).fetchone()
    run = connection.execute('SELECT * FROM ranking_runs WHERE project_id=%s ORDER BY created_at DESC,id DESC LIMIT 1', (project_id,)).fetchone()
    return bool(run and run['id'] == ranking_id and matrix and not ranking_json(run, context, matrix['revision'])['stale'])


def decision_json(row, current):
    return {'id': str(row['id']), 'ranking_id': str(row['ranking_id']), 'version': row['version'],
            'snapshot': row['snapshot'], 'actor': row['actor'], 'created_at': row['created_at'].isoformat(),
            'stale': not current}


@app.get('/api/projects/{project_id}/decisions')
def get_decisions(project_id: UUID):
    with database.connect() as connection:
        state=project_read.load(connection,project_id,project_read.MATRIX_PARTS+('run_head','history'))
    rows=state.get('history');current=False
    if rows:
        try:
            _,_,_,context=state.matrix_context(eligibility_supplier)
            run=state.get('run_head');matrix=state.get('matrix')
            current=bool(run and run['id']==rows[0]['ranking_id'] and matrix and run['context']==context and run['matrix_revision']==matrix['revision'])
        except HTTPException:pass
    return {'decisions':[decision_json(row,current if index==0 else False) for index,row in enumerate(rows)]}


@app.post('/api/projects/{project_id}/decisions')
def confirm_decision(project_id: UUID, payload: DecisionRequest):
    from psycopg.types.json import Jsonb
    request = payload.model_dump(mode='json')
    with database.connect() as connection:
        # All input mutations take the same project lock; confirmation sees one coherent version.
        require_project(connection, project_id)
        duplicate = connection.execute('SELECT * FROM project_decisions WHERE id=%s', (payload.id,)).fetchone()
        if duplicate:
            if duplicate['project_id'] != project_id or duplicate['request'] != request or str(duplicate.get('actor_id')) != str(auth.actor_id()):
                raise HTTPException(409, 'This confirmation identifier was already used. Reload the decision.')
            return decision_json(duplicate, decision_current(connection, project_id, duplicate['ranking_id']))
        latest = connection.execute('SELECT * FROM project_decisions WHERE project_id=%s ORDER BY version DESC LIMIT 1', (project_id,)).fetchone()
        if payload.expected_version != (latest['version'] if latest else 0):
            raise HTTPException(409, 'A decision was confirmed in another window. Reload before revising it.')
        if not decision_current(connection, project_id, payload.ranking_id):
            raise HTTPException(409, 'Rankings or project inputs changed. Calculate current rankings before confirming a decision.')
        run = connection.execute('SELECT * FROM ranking_runs WHERE id=%s AND project_id=%s', (payload.ranking_id, project_id)).fetchone()
        rows = run['snapshot']['result']['rows']
        chosen = next((r for r in rows if r['id'] == str(payload.supplier_id)), None)
        leaders = [r for r in rows if r['rank'] == 1]
        if payload.action != 'defer' and chosen is None:
            raise HTTPException(422, 'Choose a supplier from the current eligible ranking.')
        if payload.action == 'approve' and (len(leaders) != 1 or chosen['rank'] != 1):
            raise HTTPException(422, 'Recommended approval requires a single highest-ranked supplier. Explain an alternative selection for ties or other suppliers.')
        if payload.action == 'alternative' and len(leaders) == 1 and chosen['rank'] == 1:
            raise HTTPException(422, 'Use recommended approval for the single highest-ranked supplier.')
        project = connection.execute('SELECT * FROM purchasing_projects WHERE id=%s', (project_id,)).fetchone()
        snapshot = {'action': payload.action, 'supplier': chosen, 'reason': payload.reason,
                    'revision_reason': payload.revision_reason, 'project': ProjectFields(**project).model_dump(mode='json'),
                    'ranking': run['snapshot']}
        criteria, eligible, _, _ = matrix_context(connection, project_id)
        scenarios=connection.execute('SELECT * FROM sensitivity_scenarios WHERE project_id=%s AND baseline_id=%s ORDER BY created_at,id',(project_id,payload.ranking_id)).fetchall()
        snapshot['sensitivity_scenarios']=[scenario_json(r) for r in scenarios]
        snapshot['actor_id']=auth.actor_id()
        snapshot['actor_role']=auth.actor()['role']
        snapshot['reference'] = f"PRJ-{project['project_number']:06d}"
        active_weights = connection.execute('SELECT method,provenance FROM project_weights WHERE project_id=%s', (project_id,)).fetchone()
        snapshot['weight_method'] = {'ahp':'AHP pairwise weighting (approved)','ai':'AI-assisted weighting (approved)','manual':'Manual percentage weighting (approved)'}[active_weights['method']]
        snapshot['weight_provenance'] = active_weights['provenance']
        snapshot['eligibility'] = {'configuration': criteria['configuration'], 'suppliers': eligible}
        from evidence import metadata,COLUMNS
        evidence_rows=connection.execute(f'SELECT {COLUMNS} FROM supplier_evidence WHERE project_id=%s AND archived_at IS NULL ORDER BY created_at,id',(project_id,)).fetchall()
        eligible_ids={s['id'] for s in eligible}
        snapshot['evidence_files']=[metadata(f) for f in evidence_rows if str(f['supplier_id']) in eligible_ids]
        row = connection.execute('''INSERT INTO project_decisions(id,project_id,ranking_id,version,request,snapshot,actor,actor_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *''',
            (payload.id, project_id, payload.ranking_id, payload.expected_version + 1, Jsonb(request), Jsonb(snapshot), auth.actor_label(),auth.actor_id())).fetchone()
        return decision_json(row, True)


def saved_report(project_id, decision_id):
    from reports import report_data
    with database.connect() as connection:
        row = connection.execute('SELECT * FROM project_decisions WHERE project_id=%s AND id=%s', (project_id, decision_id)).fetchone()
        if not row:
            raise HTTPException(404, 'Saved decision not found for this project.')
        return report_data(row)


@app.get('/api/projects/{project_id}/decisions/{decision_id}/report')
def get_decision_report(project_id: UUID, decision_id: UUID):
    return saved_report(project_id, decision_id)


@app.get('/api/projects/{project_id}/decisions/{decision_id}/report.pdf')
def download_decision_report(project_id: UUID, decision_id: UUID):
    from reports import render_pdf
    report = saved_report(project_id, decision_id)
    try:
        content = render_pdf(report)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    return Response(content, media_type='application/pdf', headers={
        'Content-Disposition': f'attachment; filename="SSDSS-decision-{decision_id}-v{report["version"]}.pdf"',
        'Cache-Control': 'no-store',
    })


class AhpSave(BaseModel):
    judgments: dict[str, str | None] = Field(max_length=105)
    criteria_revision: int = Field(gt=0)
    expected_revision: int = Field(ge=0)
    expected_weight_revision: int = Field(ge=0)
    approved: bool = False


def ahp_context(connection, project_id):
    import ahp
    criteria = weighting_criteria(connection, project_id)
    selected = [c for c in criteria['configuration']['criteria'] if c['selected']]
    if len(selected) > 15:
        raise HTTPException(422, 'AHP supports up to 15 scoring criteria. Manual weighting supports larger sets.')
    keys = [a+':'+b for a,b in ahp.pairs([c['id'] for c in selected])]
    draft = connection.execute('SELECT * FROM project_ahp WHERE project_id=%s', (project_id,)).fetchone()
    weights = connection.execute('SELECT * FROM project_weights WHERE project_id=%s', (project_id,)).fetchone()
    return criteria, selected, keys, draft, weights


def ahp_json(criteria, selected, keys, draft, weights):
    import ahp
    current = bool(draft and draft['criteria_revision'] == criteria['revision'])
    judgments = draft['judgments'] if current else {k:None for k in keys}
    result = ahp.calculate([c['id'] for c in selected], judgments) if all(judgments.get(k) for k in keys) else None
    approved = bool(current and weights and weights['approved'] and weights['method']=='ahp'
                    and weights['criteria_revision']==criteria['revision'] and weights['provenance'].get('ahp_revision')==draft['revision'])
    return {'criteria':selected,'criteria_revision':criteria['revision'],'judgments':judgments,'result':result,
            'revision':draft['revision'] if draft else 0,'weight_revision':weights['revision'] if weights else 0,
            'approved':approved,'needs_review':bool(draft and not current),'active_method':weights['method'] if weights else None}


def validate_ahp(payload, criteria, keys):
    import ahp
    if payload.criteria_revision != criteria['revision']:
        raise HTTPException(409, 'Criteria changed. Reload and review the AHP comparisons.')
    if set(payload.judgments) != set(keys) or any(v is not None and v not in ahp.SCALE for v in payload.judgments.values()):
        raise HTTPException(422, 'Use exactly the selected criterion pairs and the allowed comparison scale.')


@app.get('/api/projects/{project_id}/weights/ahp')
def get_ahp(project_id: UUID):
    import ahp
    with database.connect() as connection:
        state=project_read.load(connection,project_id,('suppliers','criteria','weights','ahp'))
    criteria=state.criteria();selected=[c for c in criteria['configuration']['criteria'] if c['selected']]
    if len(selected)>15:raise HTTPException(422,'AHP supports up to 15 scoring criteria. Manual weighting supports larger sets.')
    keys=[a+':'+b for a,b in ahp.pairs([c['id'] for c in selected])]
    return ahp_json(criteria,selected,keys,state.get('ahp'),state.get('weights'))


@app.post('/api/projects/{project_id}/weights/ahp/calculate')
def calculate_ahp(project_id: UUID, payload: AhpSave):
    import ahp
    with database.connect() as connection:
        criteria,selected,keys,_,_ = ahp_context(connection, project_id)
        validate_ahp(payload,criteria,keys)
        try: return ahp.calculate([c['id'] for c in selected],payload.judgments)
        except ValueError as error: raise HTTPException(422,str(error)) from None


@app.put('/api/projects/{project_id}/weights/ahp')
def save_ahp(project_id: UUID, payload: AhpSave):
    import ahp
    from psycopg.types.json import Jsonb
    with database.connect() as connection:
        criteria,selected,keys,draft,weights = ahp_context(connection, project_id)
        validate_ahp(payload,criteria,keys)
        current = ahp_json(criteria,selected,keys,draft,weights)
        if draft and draft['criteria_revision']==payload.criteria_revision and draft['judgments']==payload.judgments and current['approved']==payload.approved:
            return current
        if payload.expected_revision != current['revision'] or payload.expected_weight_revision != current['weight_revision']:
            raise HTTPException(409, 'Comparisons or active weights changed in another window. Your answers are kept. Reload before saving.')
        result = None
        if payload.approved:
            try: result = ahp.calculate([c['id'] for c in selected],payload.judgments)
            except ValueError as error: raise HTTPException(422,str(error)) from None
            if not result['acceptable']:
                raise HTTPException(422, 'Consistency ratio exceeds 0.10. Review comparisons before approval.')
        draft = connection.execute('''INSERT INTO project_ahp(project_id,judgments,criteria_revision,revision) VALUES (%s,%s,%s,1)
            ON CONFLICT(project_id) DO UPDATE SET judgments=EXCLUDED.judgments,criteria_revision=EXCLUDED.criteria_revision,
            revision=project_ahp.revision+1,updated_at=clock_timestamp() RETURNING *''',
            (project_id,Jsonb(payload.judgments),payload.criteria_revision)).fetchone()
        if payload.approved:
            provenance={'ahp_revision':draft['revision'],'judgments':payload.judgments,'result':result,'reviewer':auth.actor_label(),'reviewer_id':auth.actor_id(),'reviewed_at':datetime.now(timezone.utc).isoformat()}
            weights = connection.execute('''INSERT INTO project_weights(project_id,weights,criteria_revision,revision,approved,method,provenance)
                VALUES (%s,%s,%s,1,true,'ahp',%s) ON CONFLICT(project_id) DO UPDATE SET weights=EXCLUDED.weights,
                criteria_revision=EXCLUDED.criteria_revision,revision=project_weights.revision+1,approved=true,
                method='ahp',provenance=EXCLUDED.provenance,updated_at=clock_timestamp() RETURNING *''',
                (project_id,Jsonb(result['weights']),payload.criteria_revision,Jsonb(provenance))).fetchone()
        elif weights and weights['method']=='ahp' and weights['approved']:
            weights = connection.execute('UPDATE project_weights SET approved=false,revision=revision+1,updated_at=clock_timestamp() WHERE project_id=%s RETURNING *', (project_id,)).fetchone()
        history_result = result or (ahp.calculate([c['id'] for c in selected],payload.judgments) if all(payload.judgments.values()) else None)
        connection.execute('INSERT INTO project_ahp_versions(project_id,revision,snapshot) VALUES (%s,%s,%s)',
            (project_id,draft['revision'],Jsonb({'criteria':selected,'criteria_revision':criteria['revision'],'judgments':payload.judgments,'result':history_result,'approved':payload.approved,'reviewer':auth.actor_label(),'reviewer_id':auth.actor_id()})))
        touch_project(connection,project_id)
        return ahp_json(criteria,selected,keys,draft,weights)


@app.get('/api/projects/{project_id}/weights/ahp/history')
def ahp_history(project_id: UUID):
    with database.connect() as connection:
        require_project(connection, project_id)
        rows = connection.execute('SELECT revision,snapshot,created_at FROM project_ahp_versions WHERE project_id=%s ORDER BY revision DESC LIMIT 20',(project_id,)).fetchall()
        return {'versions':[{'revision':r['revision'],'snapshot':r['snapshot'],'created_at':r['created_at'].isoformat()} for r in rows]}


class AISuggestionRequest(BaseModel):
    id: UUID
    criteria_revision: int = Field(gt=0)
    expected_revision: int = Field(ge=0)
    priorities: str = Field(min_length=1,max_length=2000)
    consent: Literal[True]
    # The client confirms the displayed mode. It cannot choose the provider.
    expected_mode: Literal['cloudflare','offline'] | None = None

    @field_validator('priorities',mode='before')
    @classmethod
    def valid_priorities(cls,value):
        value=value.strip() if isinstance(value,str) else value
        if not value:raise ValueError('Describe your purchasing priorities.')
        return value


class AIWeightsSave(ManualWeightsSave):
    suggestion_id: UUID
    expected_weight_revision: int = Field(ge=0)
    notes: str = Field(default='',max_length=2000)


def ai_context(connection,project_id):
    import ai_weighting
    criteria=weighting_criteria(connection,project_id)
    selected=[c for c in criteria['configuration']['criteria'] if c['selected']]
    category=connection.execute('SELECT category FROM purchasing_projects WHERE id=%s',(project_id,)).fetchone()['category']
    context=ai_weighting.input_context(category,selected)
    return criteria,selected,context,ai_weighting.fingerprint(context,criteria['revision'])


def ai_view(criteria,selected,context,token,draft,weights,suggestion):
    import cloudflare_ai
    current=bool(draft and draft['context']==token)
    approved=bool(current and weights and weights['approved'] and weights['method']=='ai' and weights['criteria_revision']==criteria['revision'] and weights['provenance'].get('ai_revision')==draft['revision'])
    try:
        if billing.ai_mode() == 'cloudflare':
            cloudflare_ai.settings()
        configured=True
    except cloudflare_ai.AIConnectionError:configured=False
    return {'criteria':selected,'criteria_revision':criteria['revision'],'context':context,'revision':draft['revision'] if draft else 0,
            'weight_revision':weights['revision'] if weights else 0,'weights':draft['weights'] if current else {c['id']:'0.00' for c in selected},
            'notes':draft['notes'] if current else '', 'suggestion':{'id':str(suggestion['id']),**suggestion['snapshot']} if suggestion else None,
            'approved':approved,'needs_review':bool(draft and not current),'active_method':weights['method'] if weights else None,'configured':configured,
            'simulation':billing.ai_mode() == 'offline'}



def ai_state(connection,project_id):
    criteria,selected,context,token=ai_context(connection,project_id)
    draft=connection.execute('SELECT * FROM project_ai_drafts WHERE project_id=%s',(project_id,)).fetchone()
    weights=connection.execute('SELECT * FROM project_weights WHERE project_id=%s',(project_id,)).fetchone()
    suggestion=connection.execute('SELECT * FROM project_ai_suggestions WHERE id=%s AND project_id=%s',(draft['suggestion_id'],project_id)).fetchone() if draft else None
    return ai_view(criteria,selected,context,token,draft,weights,suggestion)


def record_ai_version(connection,project_id,revision,snapshot):
    snapshot={**snapshot,'recorded_by':auth.actor_label(),'recorded_by_id':auth.actor_id()}
    from psycopg.types.json import Jsonb
    connection.execute('INSERT INTO project_ai_versions(project_id,revision,snapshot) VALUES (%s,%s,%s)',(project_id,revision,Jsonb(snapshot)))


@app.get('/api/projects/{project_id}/weights/ai')
def get_ai_weights(project_id:UUID):
    import ai_weighting
    with database.connect() as connection:
        state=project_read.load(connection,project_id,('suppliers','criteria','weights','ai_draft','ai_suggestion'))
    criteria=state.criteria();selected=[c for c in criteria['configuration']['criteria'] if c['selected']]
    context=ai_weighting.input_context(state.project['category'],selected)
    token=ai_weighting.fingerprint(context,criteria['revision'])
    return ai_view(criteria,selected,context,token,state.get('ai_draft'),state.get('weights'),state.get('ai_suggestion'))


@app.post('/api/projects/{project_id}/weights/ai/suggest')
def suggest_ai_weights(project_id:UUID,payload:AISuggestionRequest):
    mode = billing.ai_mode()
    if (billing.demo_enabled() or payload.expected_mode is not None) and payload.expected_mode != mode:
        raise HTTPException(409,'AI mode changed. Reload the page and review the data sharing notice before continuing.')
    inputs = [mode, payload.criteria_revision, payload.expected_revision, payload.priorities]
    with ai_reservation(project_id, 'weights', inputs, payload.id):
        return _suggest_ai_weights(project_id, payload, mode)


def _suggest_ai_weights(project_id, payload, mode):
    import ai_weighting,cloudflare_ai
    from psycopg.types.json import Jsonb
    request=payload.model_dump(mode='json',exclude_none=True)
    request.update(actor=str(auth.actor_id()), workspace=str(database.workspace.get()), mode=mode)
    with database.connect() as connection:
        criteria,selected,context,token=ai_context(connection,project_id)
        def existing(connection, latest_token):
            found=connection.execute('SELECT * FROM project_ai_suggestions WHERE id=%s',(payload.id,)).fetchone()
            if not found:return None
            if (found['project_id']!=project_id or found['request']!=request
                    or found['context']!=token or latest_token!=token):
                raise HTTPException(409,'This request identifier was already used or inputs changed. Reload before requesting suggestions.')
            draft=connection.execute('SELECT * FROM project_ai_drafts WHERE project_id=%s',(project_id,)).fetchone()
            if not draft or draft['suggestion_id']!=payload.id:raise HTTPException(409,'This suggestion was already saved. Reload the current AI draft.')
            return ai_state(connection,project_id)
        found=existing(connection, token)
        if found:return found
        draft=connection.execute('SELECT revision FROM project_ai_drafts WHERE project_id=%s',(project_id,)).fetchone()
        if payload.criteria_revision!=criteria['revision'] or payload.expected_revision!=(draft['revision'] if draft else 0):
            raise HTTPException(409,'Criteria or the AI draft changed. Reload before requesting suggestions.')
    # The remote call runs outside the transaction: it must not hold project locks for 25 seconds.
    try:
        if mode == 'offline':
            from demo import sample_suggestion
            result = sample_suggestion(context)
        else:
            billing.hosted.reserve_ai()
            result = ai_weighting.generate_suggestion(context,payload.priorities)
    except cloudflare_ai.AIConnectionError as error:raise HTTPException(503,str(error)) from None
    with database.connect() as connection:
        _,_,_,latest_token=ai_context(connection,project_id)
        found=existing(connection, latest_token)
        if found:return found
        draft=connection.execute('SELECT revision FROM project_ai_drafts WHERE project_id=%s',(project_id,)).fetchone()
        if token!=latest_token or payload.expected_revision!=(draft['revision'] if draft else 0):
            raise HTTPException(409,'Project context or AI draft changed during generation. Your saved work was kept. Reload and try again.')
        snapshot={'provider':'Cloudflare Workers AI','model':cloudflare_ai.MODEL,'generated_at':datetime.now(timezone.utc).isoformat(),'priorities':payload.priorities,'input_context':context,'criteria_revision':payload.criteria_revision,**result}
        connection.execute('INSERT INTO project_ai_suggestions(id,project_id,request,context,snapshot) VALUES (%s,%s,%s,%s,%s)',(payload.id,project_id,Jsonb(request),token,Jsonb(snapshot)))
        revision=payload.expected_revision+1
        connection.execute('''INSERT INTO project_ai_drafts(project_id,suggestion_id,weights,context,revision) VALUES (%s,%s,%s,%s,%s)
            ON CONFLICT(project_id) DO UPDATE SET suggestion_id=EXCLUDED.suggestion_id,weights=EXCLUDED.weights,notes='',context=EXCLUDED.context,revision=EXCLUDED.revision,updated_at=clock_timestamp()''',
            (project_id,payload.id,Jsonb(result['weights']),token,revision))
        record_ai_version(connection,project_id,revision,{'event':'suggestion','suggestion':snapshot,'weights':result['weights'],'approved':False,'notes':''})
        touch_project(connection,project_id)
        return ai_state(connection,project_id)


@app.put('/api/projects/{project_id}/weights/ai')
def save_ai_weights(project_id:UUID,payload:AIWeightsSave):
    from psycopg.types.json import Jsonb
    with database.connect() as connection:
        criteria,selected,_,token=ai_context(connection,project_id)
        draft=connection.execute('SELECT * FROM project_ai_drafts WHERE project_id=%s',(project_id,)).fetchone()
        suggestion=connection.execute('SELECT * FROM project_ai_suggestions WHERE id=%s AND project_id=%s',(payload.suggestion_id,project_id)).fetchone()
        if not draft or not suggestion or suggestion['context']!=token or draft['context']!=token or payload.criteria_revision!=criteria['revision']:
            raise HTTPException(409,'The AI suggestion is missing or out of date. Reload and request a current suggestion.')
        if draft['suggestion_id']!=payload.suggestion_id or set(payload.weights)!={c['id'] for c in selected}:
            raise HTTPException(422,'Use the current AI suggestion and exactly the selected scoring criteria.')
        values={k:format(v,'.2f') for k,v in payload.weights.items()};notes=payload.notes.strip()
        current=ai_state(connection,project_id)
        if draft['weights']==values and draft['notes']==notes and current['approved']==payload.approved:return current
        if payload.expected_revision!=draft['revision'] or payload.expected_weight_revision!=current['weight_revision']:
            raise HTTPException(409,'AI draft or active weights changed in another window. Your edits are kept. Reload before saving.')
        revision=draft['revision']+1
        connection.execute('UPDATE project_ai_drafts SET weights=%s,notes=%s,revision=%s,updated_at=clock_timestamp() WHERE project_id=%s',(Jsonb(values),notes,revision,project_id))
        snapshot={'ai_revision':revision,'suggestion_id':str(payload.suggestion_id),'suggestion':suggestion['snapshot'],'applied_weights':values,'notes':notes,'context':token, 'reviewer':auth.actor_label(),'reviewer_id':auth.actor_id(),'reviewed_at':datetime.now(timezone.utc).isoformat() if payload.approved else None}
        if payload.approved:
            connection.execute('''INSERT INTO project_weights(project_id,weights,criteria_revision,revision,approved,method,provenance) VALUES (%s,%s,%s,1,true,'ai',%s)
                ON CONFLICT(project_id) DO UPDATE SET weights=EXCLUDED.weights,criteria_revision=EXCLUDED.criteria_revision,
                revision=project_weights.revision+1,approved=true,method='ai',provenance=EXCLUDED.provenance,updated_at=clock_timestamp()''',
                (project_id,Jsonb(values),payload.criteria_revision,Jsonb(snapshot)))
        # An edited draft is independent of the last approved project_weights row.
        record_ai_version(connection,project_id,revision,{'event':'approval' if payload.approved else 'draft','suggestion':suggestion['snapshot'],'weights':values,'notes':notes,'approved':payload.approved})
        touch_project(connection,project_id)
        return ai_state(connection,project_id)


@app.get('/api/projects/{project_id}/weights/ai/history')
def get_ai_history(project_id:UUID):
    with database.connect() as connection:
        require_project(connection,project_id)
        rows=connection.execute('SELECT revision,snapshot,created_at FROM project_ai_versions WHERE project_id=%s ORDER BY revision DESC LIMIT 20',(project_id,)).fetchall()
        return {'versions':[{'revision':r['revision'],'snapshot':r['snapshot'],'created_at':r['created_at'].isoformat()} for r in rows]}


def evidence_owner(connection,project_id,supplier_id):
    require_project(connection,project_id)
    supplier=connection.execute('SELECT * FROM project_suppliers WHERE id=%s AND project_id=%s',(supplier_id,project_id)).fetchone()
    if not supplier:raise HTTPException(404,'Supplier not found in this project.')
    criteria=connection.execute('SELECT * FROM project_criteria WHERE project_id=%s',(project_id,)).fetchone()
    return supplier,criteria


def evidence_limits(connection,project_id):
    import evidence
    usage=connection.execute('SELECT COALESCE(sum(size_bytes),0) AS used,count(*) AS total FROM supplier_evidence WHERE project_id=%s',(project_id,)).fetchone()
    return {'used_bytes':usage['used'],'max_bytes':evidence.MAX_PROJECT_BYTES,'file_max_bytes':evidence.MAX_FILE_BYTES,
            'active_limit':evidence.MAX_ACTIVE_FILES,'stored_files':usage['total'],'stored_file_limit':evidence.MAX_PROJECT_FILES}


@app.get('/api/projects/{project_id}/suppliers/{supplier_id}/evidence')
def list_evidence(project_id:UUID,supplier_id:UUID):
    from evidence import COLUMNS,metadata
    with database.connect() as connection:
        supplier,criteria=evidence_owner(connection,project_id,supplier_id)
        rows=connection.execute(f'SELECT {COLUMNS} FROM supplier_evidence WHERE project_id=%s AND supplier_id=%s AND archived_at IS NULL ORDER BY created_at,id',(project_id,supplier_id)).fetchall()
        return {'files':[metadata(r) for r in rows],'evidence_revision':supplier['evidence_revision'],'limits':evidence_limits(connection,project_id)}


def store_evidence(project_id,supplier_id,document_id,filename,criteria_revision,supplier_updated_at,evidence_revision,check_id,content):
    import evidence
    from pdf_validation import PdfValidationUnavailable
    try:filename,mime,digest=evidence.validate_file(filename,content)
    except PdfValidationUnavailable as error:raise HTTPException(503,str(error),headers={'Retry-After':'5'}) from None
    except ValueError as error:raise HTTPException(422,str(error)) from None
    with database.connect() as connection:
        supplier,criteria=evidence_owner(connection,project_id,supplier_id)
        old=connection.execute(f'SELECT {evidence.COLUMNS} FROM supplier_evidence WHERE id=%s',(document_id,)).fetchone()
        if old:
            if old['project_id']!=project_id or old['supplier_id']!=supplier_id or old['filename']!=filename or old['sha256']!=digest or old['check_id']!=check_id or old['criteria_revision']!=criteria_revision or old['archived_at']:
                raise HTTPException(409,'This upload identifier was already used. Choose the file again to start a new upload.')
            return {'file':evidence.metadata(old),'evidence_revision':supplier['evidence_revision']}
        if not criteria or criteria['revision']!=criteria_revision or not same_instant(supplier['updated_at'], supplier_updated_at) or supplier['evidence_revision']!=evidence_revision:
            raise HTTPException(409,'Supplier, criteria or files changed. Cancel and refresh the review before uploading.')
        checks={c['id']:c for c in criteria['configuration']['mandatory_checks']}
        if check_id is not None and check_id not in checks:raise HTTPException(422,'Choose a current mandatory requirement or General supplier evidence.')
        usage=evidence_limits(connection,project_id)
        active=connection.execute('SELECT count(*) AS total FROM supplier_evidence WHERE project_id=%s AND supplier_id=%s AND archived_at IS NULL',(project_id,supplier_id)).fetchone()['total']
        if active>=evidence.MAX_ACTIVE_FILES or usage['used_bytes']+len(content)>evidence.MAX_PROJECT_BYTES or usage['stored_files']>=evidence.MAX_PROJECT_FILES:
            raise HTTPException(422,'Evidence storage limit reached: 10 active files per supplier, 20 MiB and 100 retained files per project. Archived files count toward retained storage.')
        row=connection.execute(f'''INSERT INTO supplier_evidence(id,project_id,supplier_id,supplier_name,filename,mime_type,size_bytes,sha256,content,check_id,check_name,criteria_revision,uploaded_by,uploaded_by_id)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING {evidence.COLUMNS}''',
            (document_id,project_id,supplier_id,supplier['name'],filename,mime,len(content),digest,content,check_id,checks[check_id]['name'] if check_id else None,criteria_revision,auth.actor_label(),auth.actor_id())).fetchone()
        connection.execute('UPDATE project_suppliers SET evidence_revision=evidence_revision+1 WHERE id=%s',(supplier_id,))
        touch_project(connection,project_id)
        return {'file':evidence.metadata(row),'evidence_revision':supplier['evidence_revision']+1}


@app.put('/api/projects/{project_id}/suppliers/{supplier_id}/evidence/{document_id}')
async def upload_evidence(project_id:UUID,supplier_id:UUID,document_id:UUID,request:Request,
                          filename:str=Query(min_length=1,max_length=180),criteria_revision:int=Query(gt=0),
                          supplier_updated_at:datetime=Query(),evidence_revision:int=Query(ge=0),check_id:str|None=Query(default=None,max_length=64)):
    from evidence import MAX_FILE_BYTES
    from starlette.concurrency import run_in_threadpool
    length=request.headers.get('content-length','')
    if length.isdigit() and int(length)>MAX_FILE_BYTES:raise HTTPException(413,'Each document must be 2 MiB or smaller.')
    content=bytearray()
    async for chunk in request.stream():
        if len(content)+len(chunk)>MAX_FILE_BYTES:raise HTTPException(413,'Each document must be 2 MiB or smaller.')
        content.extend(chunk)
    return await run_in_threadpool(store_evidence,project_id,supplier_id,document_id,filename,criteria_revision,supplier_updated_at,evidence_revision,check_id,bytes(content))


@app.delete('/api/projects/{project_id}/suppliers/{supplier_id}/evidence/{document_id}')
def archive_evidence(project_id:UUID,supplier_id:UUID,document_id:UUID,evidence_revision:int=Query(ge=0)):
    with database.connect() as connection:
        supplier,_=evidence_owner(connection,project_id,supplier_id)
        row=connection.execute('SELECT id,archived_at FROM supplier_evidence WHERE id=%s AND project_id=%s AND supplier_id=%s',(document_id,project_id,supplier_id)).fetchone()
        if not row:raise HTTPException(404,'Evidence document not found in this project and supplier.')
        if row['archived_at']:return {'evidence_revision':supplier['evidence_revision']}
        if supplier['evidence_revision']!=evidence_revision:raise HTTPException(409,'Evidence files changed in another window. Cancel and refresh the review before removing a file.')
        connection.execute('UPDATE supplier_evidence SET archived_at=clock_timestamp() WHERE id=%s',(document_id,))
        connection.execute('UPDATE project_suppliers SET evidence_revision=evidence_revision+1 WHERE id=%s',(supplier_id,))
        touch_project(connection,project_id)
        return {'evidence_revision':supplier['evidence_revision']+1}


@app.get('/api/projects/{project_id}/suppliers/{supplier_id}/evidence/{document_id}/content')
def download_evidence(project_id:UUID,supplier_id:UUID,document_id:UUID):
    from urllib.parse import quote
    with database.connect() as connection:
        # Archived documents remain available to historical reports, even after supplier removal.
        row=connection.execute('SELECT filename,mime_type,content FROM supplier_evidence WHERE id=%s AND project_id=%s AND supplier_id=%s',(document_id,project_id,supplier_id)).fetchone()
        if not row:raise HTTPException(404,'Evidence document not found in this project and supplier.')
    extension='.pdf' if row['mime_type']=='application/pdf' else '.txt'
    return Response(bytes(row['content']),media_type=row['mime_type'],headers={
        'Content-Disposition':f"attachment; filename=\"SSDSS-evidence-{document_id}{extension}\"; filename*=UTF-8''{quote(row['filename'],safe='')}",
        'X-Content-Type-Options':'nosniff','Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; sandbox"})


from workspace import router as workspace_router
app.include_router(workspace_router)
