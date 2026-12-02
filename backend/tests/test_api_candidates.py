"""Spec 004: substitute candidates GET /api/jobs/{id}/candidates (AC-1-AC-3)."""

from datetime import date

from fastapi.testclient import TestClient

from app.domain.selection_models import CandidateResult
from app.seed import scenario
from app.services.candidates import evaluate_job_candidates
from tests.helpers import (
    app_session,
    job_by_customer,
    record_laura_absence,
    snapshot,
)

TUESDAY = date(2026, 12, 8)
WEDNESDAY = date(2026, 12, 9)

JOB_FIELDS = {
    "id",
    "date",
    "start_time",
    "end_time",
    "duration_min",
    "status",
    "version",
    "customer_id",
    "customer_name",
    "municipality",
    "area",
    "access_type",
    "assigned_cleaner_id",
    "assigned_cleaner_name",
}


def _get(client: TestClient, job_id: int):
    return client.get(f"/api/jobs/{job_id}/candidates")


def _expected_candidates(result: CandidateResult) -> list[dict]:
    return [
        {
            "cleaner_id": c.cleaner_id,
            "name": c.name,
            "total": c.total,
            "factors": [
                {
                    "key": f.key.value,
                    "label": f.label,
                    "points": f.points,
                    "max_points": f.max_points,
                    "reason": f.reason,
                }
                for f in c.factors
            ],
            "start_time": c.start_time.isoformat(),
            "lateness_min": c.lateness_min,
            "travel_min": c.travel_min,
            "door_confirmation_required": c.door_confirmation_required,
            "key_available": c.key_available,
        }
        for c in result.candidates
    ]


def _expected_excluded(result: CandidateResult) -> list[dict]:
    return [
        {
            "cleaner_id": e.cleaner_id,
            "name": e.name,
            "reasons": [{"code": r.code.value, "text": r.text} for r in e.reasons],
        }
        for e in result.excluded
    ]


def test_ac1_candidates_match_service_result(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = job_by_customer(client, scenario.LEPPAVAARA_CUSTOMER_NAME, TUESDAY)
    with app_session(client) as session:
        before = snapshot(session)
        expected = evaluate_job_candidates(session, job_id)

    response = _get(client, job_id)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"job", "key_holder_name", "candidates", "excluded"}
    candidates = [{k: v for k, v in c.items() if k != "door_question"} for c in body["candidates"]]
    assert candidates == _expected_candidates(expected)
    assert body["excluded"] == _expected_excluded(expected)
    assert expected.candidates and expected.excluded  # the comparison is not trivial

    job = body["job"]
    assert set(job) == JOB_FIELDS
    assert job["id"] == job_id
    assert job["customer_name"] == scenario.LEPPAVAARA_CUSTOMER_NAME
    assert (job["date"], job["start_time"], job["end_time"]) == (
        "2026-12-08",
        "12:30:00",
        "15:30:00",
    )
    assert (job["duration_min"], job["status"], job["version"]) == (180, "NEEDS_ACTION", 2)
    assert (job["area"], job["access_type"]) == ("Leppävaara", "CUSTOMER_OPENS")
    assert job["assigned_cleaner_name"] == scenario.LAURA_NAME

    with app_session(client) as session:
        assert snapshot(session) == before


def test_ac1_door_question_only_when_confirmation_required(client: TestClient) -> None:
    record_laura_absence(client)
    leppavaara = _get(
        client, job_by_customer(client, scenario.LEPPAVAARA_CUSTOMER_NAME, TUESDAY)
    ).json()
    lauttasaari = _get(
        client, job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)
    ).json()

    marko = next(c for c in leppavaara["candidates"] if c["name"] == scenario.MARKO_NAME)
    assert marko["door_confirmation_required"] is True
    assert marko["door_question"] == (
        "Hei! Siivoojasi ei pääse siivoukseen ti 8.12.2026 klo 12.30.\n"
        "Sijaisena voisi tulla Marko N., joka ehtii perille klo 13.15.\n"
        "Voitko avata oven hänelle silloin? Vastaa tähän viestiin.\n"
        "Terveisin työnjohto"
    )
    for candidate in leppavaara["candidates"]:
        assert (candidate["door_question"] is not None) == candidate["door_confirmation_required"]
    assert lauttasaari["candidates"]
    assert all(c["door_question"] is None for c in lauttasaari["candidates"])


def test_ac1_key_holder_name(client: TestClient) -> None:
    record_laura_absence(client)
    kerava = _get(client, job_by_customer(client, scenario.KERAVA_CUSTOMER_NAME, WEDNESDAY))
    lauttasaari = _get(client, job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY))

    assert kerava.json()["key_holder_name"] == scenario.LAURA_NAME
    assert lauttasaari.json()["key_holder_name"] is None


def test_ac2_unknown_job_is_404(client: TestClient) -> None:
    response = _get(client, 999_999)

    assert response.status_code == 404
    assert response.json() == {"code": "JOB_NOT_FOUND", "detail": "Keikkaa ei löydy."}


def test_ac2_candidates_for_job_in_any_status(client: TestClient) -> None:
    # Without the absence the job is still SCHEDULED.
    job_id = job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)

    response = _get(client, job_id)

    assert response.status_code == 200
    assert response.json()["job"]["status"] == "SCHEDULED"
    assert response.json()["candidates"]


def test_ac3_lauttasaari_best_is_sari_via_api(client: TestClient) -> None:
    record_laura_absence(client)
    job_id = job_by_customer(client, scenario.LAUTTASAARI_CUSTOMER_NAME, TUESDAY)

    best = _get(client, job_id).json()["candidates"][0]

    assert best["name"] == scenario.SARI_NAME
    familiarity = next(f for f in best["factors"] if f["key"] == "FAMILIARITY")
    assert familiarity["reason"] == "Käynyt kohteessa 3 kertaa"
    assert (best["start_time"], best["lateness_min"]) == ("09:00:00", 0)
