# 07 · Q3-07 · AI concurrency and resilience

**Closed for API workers sharing PostgreSQL.** Stage 3 observed two upstream invocations because concurrent callers could both pass the preflight lookup before either saved a result. A unique insert after inference cannot recover consumed quota.

## Reservation

- `backend/app.py::ai_reservation` opens a dedicated connection and attempts a nonblocking PostgreSQL transaction advisory lock. The key derives from a deterministic JSON encoding, SHA-256 and PostgreSQL's extended text hash. It scopes the operation by workspace, authenticated actor and project. Weight requests include mode, criteria revision, expected draft revision and priorities. The separate request UUID lock also prevents racing the globally unique suggestion identifier. Explanation requests include ranking ID, project and sensitivity context.
- A competing call gets HTTP 409 and instructions to wait and reload. The holder releases on commit, exception or disconnection. No application row lock spans the remote call. Authorization, consent, quota, revision and persistence checks still apply. The lock does not grant data access.
- New suggestion metadata binds replay to its caller, workspace and mode. An old unscoped replay cannot establish ownership and requires reload. No historical JSON was updated. Deliberate regeneration with a new UUID and current revision remains possible. Human approval remains separate from generation.

## Counted tests

|Case|Observed|
|---|---|
|[Leader, equivalent new UUID and second process](logs/ai.txt)|200, 409, 409 with **one** simulated upstream call. Explicit new revision produced call two|
|[Same UUID and replay](logs/extra.txt)|200 and 409, one fixture call, replay made no extra call|
|[Explanations](logs/ai.txt)|Concurrent 409, failing leader 503, explicit retry 503. Two calls across the two attempts|
|[Identity boundaries](logs/actors.txt)|Two tenants completed independent calls. Different officer could not reuse the owner's UUID. Owner replay succeeded|
|[Provider failure controls](logs/extra.txt)|18 handled across approved Manual and AHP weights. Timeout, 503, 429, 401, 403, offline, malformed, invalid ID and invalid total each returned recoverable errors. Approved weights survived|

`backend/test_ai_concurrency.py` tests real database coordination. `backend/test_recommendation.py` isolates recommendation logic with a fixture context. The latter does not prove cross-process locking. See also [actor probe](probes/test_actor.py.txt) and [failure probe](probes/test_extra.py.txt).

No genuine provider request, automatic retry, model change or timeout change was made. Earlier genuine results and the timeout remain [historical evidence](../STAGE_03/10_CLOUDFLARE_AI_RESILIENCE_REPORT.md). PostgreSQL needs capacity for one additional connection per active call and a compatible idle transaction timeout. A broken connection can release the reservation while remote processing continues. This does not guarantee exactly-once billing after a crash. Monitor connection pressure and 409 rates during rollout.

---

[Stage 3.1 findings and index](15_FINAL_STAGE_03_1_REPORT.md) · [Execution ledger](logs/runs.tsv) · [Candidate identity](integrity/checkpoint.txt)
