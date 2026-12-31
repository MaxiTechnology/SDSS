"""Run the real recommendation request builder and parser against an offline transport."""
import io
import json
from copy import deepcopy
from urllib.error import HTTPError

import pytest

import cloudflare_ai as ai
import recommendation
import topsis
from cloudflare_ai import Failure
from test_recommendation import sample_snapshot


def ranking(price="60.00", quality="40.00"):
    snapshot = sample_snapshot()
    snapshot["entries"] = {"a": {"price": "80", "quality": "80"},
                           "b": {"price": "100", "quality": "100"}}
    snapshot["weights"] = {"price": price, "quality": quality}
    snapshot["result"] = topsis.calculate(snapshot["entries"], snapshot["suppliers"],
                                          snapshot["criteria"], snapshot["weights"])
    return snapshot


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setenv("SDSS_AI_TRANSPORT", "python")
    monkeypatch.setattr(ai, "settings", lambda: {"account_id": "a"*32, "token": "synthetic-only-fixture-token"})

    def invoke(reply, snapshot=None):
        snapshot = snapshot or ranking()
        original = deepcopy(snapshot)
        requests = []

        def send(request, timeout):
            payload = json.loads(request.data)
            requests.append(payload)
            assert request.full_url.endswith(ai.MODEL) and timeout == 25
            assert payload["temperature"] == 0 and payload["max_tokens"] == 500
            assert payload["response_format"]["type"] == "json_schema"
            assert "Confidential" not in repr(payload)
            assert "private category" not in repr(payload)
            if isinstance(reply, Exception):
                raise reply
            if isinstance(reply, bytes):
                return io.BytesIO(reply)
            return io.BytesIO(json.dumps({"success": True, "result": {"response": reply}}).encode())

        monkeypatch.setattr(ai._opener, "open", send)
        try:
            result, _ = recommendation.generate_recommendation({"category": "private category"}, snapshot, [])
        finally:
            assert snapshot == original
            assert len(requests) == 1
        return result, requests[0]

    return invoke


def weighted(weight):
    return {"reason_criteria": [{"reference": "C1", "weight_percent": weight}]}


@pytest.mark.parametrize("reply", [
    {"reason_criteria": ["C1"]}, '{"reason_criteria":["C1"]}',
    '```json\n{"reason_criteria":["C1"]}\n```', weighted("60.00"), json.dumps(weighted("60")),
])
def test_one_verified_advantage(run, reply):
    result, payload = run(reply)
    assert payload["response_format"]["json_schema"] == {
        "type": "object", "required": ["reason_criteria"],
        "properties": {"reason_criteria": {"type": "array", "items": {"type": "string"}}},
    }
    assert json.loads(payload["messages"][1]["content"]) == {
        "reason_candidates": [{"reference": "C1", "weight_percent": "60.00"}],
        "sensitivity_scenarios": [],
    }
    assert result.supplier_reference == "S1" and len(result.key_reasons) == 1
    assert "lower Price" in result.key_reasons[0]


@pytest.mark.parametrize("reply,code", [
    ('{"reason_criteria":[', Failure.JSON),
    ('Here is the result: {"reason_criteria":["C1"]}', Failure.JSON),
    ('{"reason_criteria":[],"reason_criteria":["C1"]}', Failure.JSON),
    (weighted(60), Failure.WEIGHT_FORMAT),
    ({"reason_criteria": [{"reference": "C1"}]}, Failure.SCHEMA),
    ({"reason_criteria": ["C1"], "claim": "invented"}, Failure.SCHEMA),
    ({"reason_criteria": [{"reference": "C1", "weight_percent": "60", "claim": "invented"}]}, Failure.SCHEMA),
    ({"reason_criteria": "C1"}, Failure.SCHEMA),
    ({"reason_criteria": ["C1"]*4}, Failure.SCHEMA),
    ({"reasons": []}, Failure.SCHEMA),
    ({"reason_criteria": None}, Failure.SCHEMA),
    (weighted("70"), Failure.WEIGHT_VALUE), (weighted("NaN"), Failure.WEIGHT_FORMAT),
    (weighted("6e1"), Failure.WEIGHT_FORMAT), (weighted("6_0"), Failure.WEIGHT_FORMAT),
    ({"reason_criteria": ["C99"]}, Failure.REFERENCE),
    ({"reason_criteria": ["C2"]}, Failure.REFERENCE),
    ({"reason_criteria": ["invented"]}, Failure.REFERENCE),
    ({"reason_criteria": ["C1", "C1"]}, Failure.DUPLICATE),
    ({"reason_criteria": []}, Failure.EVIDENCE),
    (" "*4096 + '{"reason_criteria":["C1"]}', Failure.SIZE),
    (b"x"*1048577, Failure.SIZE), (b"{", Failure.ENVELOPE), ([], Failure.ENVELOPE),
    (TimeoutError("private marker"), Failure.TIMEOUT),
    (HTTPError("fixture", 429, "private marker", None, None), Failure.RATE_LIMIT),
    (HTTPError("fixture", 503, "private marker", None, None), Failure.SERVICE),
], ids=["truncated", "prose", "duplicate-key", "numeric-weight", "missing-weight",
        "claim", "candidate-claim", "scalar", "too-many", "wrong-key", "null",
        "wrong-weight", "nonfinite", "exponent", "separator", "unknown", "tradeoff",
        "unsupported-claim", "duplicate", "empty", "large-selection", "large-envelope",
        "bad-envelope", "array-envelope", "timeout", "rate-limit", "unavailable"])
def test_fail_closed(run, reply, code):
    with pytest.raises(ai.AIConnectionError) as failure:
        run(reply)
    assert failure.value.code is code
    assert "private marker" not in str(failure.value)


@pytest.mark.parametrize("defect", ["one-supplier", "no-leader", "duplicate-supplier", "no-advantage"])
def test_insufficient_snapshot_never_reaches_provider(monkeypatch, defect):
    snapshot = ranking()
    rows = snapshot["result"]["rows"]
    if defect == "one-supplier":
        rows.pop()
    elif defect == "no-leader":
        rows[0]["rank"] = 2
    elif defect == "duplicate-supplier":
        rows[1]["id"] = rows[0]["id"]
    else:
        snapshot["entries"]["a"]["price"] = "120"
    monkeypatch.setattr(ai, "settings", lambda: pytest.fail("No provider access expected"))
    with pytest.raises(ai.AIConnectionError) as failure:
        recommendation.generate_recommendation({}, snapshot, [])
    assert failure.value.code is Failure.EVIDENCE


def test_tie_allows_only_empty_evidence(run):
    tied = ranking("50", "50")
    result, payload = run({"reason_criteria": []}, tied)
    assert result.recommendation_type == "tie" and result.supplier_reference is None
    assert json.loads(payload["messages"][1]["content"])["reason_candidates"] == []
    with pytest.raises(ai.AIConnectionError) as failure:
        run({"reason_criteria": ["C1"]}, tied)
    assert failure.value.code is Failure.REFERENCE


@pytest.mark.parametrize("weights,alias,leader", [(("75", "25"), "C1", "S1"), (("20", "80"), "C2", "S2")])
def test_recalculate_candidates_from_changed_weights(run, weights, alias, leader):
    current = ranking(*weights)
    with pytest.raises(ai.AIConnectionError):
        run(weighted("60"), current)
    result, payload = run({"reason_criteria": [alias]}, current)
    candidates = json.loads(payload["messages"][1]["content"])["reason_candidates"]
    assert [item["reference"] for item in candidates] == [alias]
    assert result.supplier_reference == leader
