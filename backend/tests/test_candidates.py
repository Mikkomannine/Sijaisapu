"""Spec 002: putting the candidates together (AC-20, AC-21) and the purity of the domain."""

import ast
from datetime import time, timedelta
from pathlib import Path

from app.domain.candidates import rank_candidates
from app.domain.enums import JobStatus
from app.domain.rules import SelectionConfig
from app.domain.selection_models import ExclusionCode, PastVisit, SelectionInput
from app.domain.travel import Point
from tests.domain_builders import (
    JOB_DAY,
    SITE,
    FixedTravelEstimator,
    cleaner,
    selection_input,
)

DOMAIN_DIR = Path(__file__).resolve().parents[1] / "app" / "domain"


def _home(cleaner_id: int) -> Point:
    return Point(61.0 + cleaner_id / 100, 25.0)


# cleaner id -> (travel from home in min, earlier visits, workday start)
_RANKING_CASES = {
    2: (40, 3, time(8, 0)),  # 30 + 5 + 25 + 10 + 10 = 80
    3: (10, 0, time(8, 54)),  # starts 9.04: 0 + 20 + 24 + 10 + 10 = 64
    4: (12, 0, time(8, 0)),  # 0 + 19 + 25 + 10 + 10 = 64, on time
    5: (30, 1, time(8, 0)),  # 10 + 10 + 25 + 10 + 10 = 65
    6: (10, 0, time(8, 0)),  # 0 + 20 + 25 + 10 + 10 = 65, shorter travel
    7: (20, 0, time(8, 0)),  # 0 + 15 + 25 + 10 + 10 = 60
    8: (20, 0, time(8, 0)),  # same as 7, larger id
}


def _ranking_input() -> tuple[SelectionInput, FixedTravelEstimator]:
    cleaners = tuple(
        cleaner(cleaner_id, home=_home(cleaner_id), workday_start=start)
        for cleaner_id, (_, _, start) in _RANKING_CASES.items()
    )
    visits = tuple(
        PastVisit(cleaner_id=cleaner_id, date=JOB_DAY - timedelta(weeks=n), status=JobStatus.DONE)
        for cleaner_id, (_, count, _) in _RANKING_CASES.items()
        for n in range(1, count + 1)
    )
    estimator = FixedTravelEstimator(
        {(_home(cleaner_id), SITE): travel for cleaner_id, (travel, _, _) in _RANKING_CASES.items()}
    )
    # Reversed, so the result order cannot come from the input order.
    selection = selection_input(cleaners=cleaners[::-1], past_visits=visits)
    return selection, estimator


def test_ac20_total_is_sum_of_factors() -> None:
    selection, estimator = _ranking_input()

    result = rank_candidates(selection, estimator)

    assert result.candidates
    for candidate in result.candidates:
        assert len(candidate.factors) == 5
        assert candidate.total == round(sum(f.points for f in candidate.factors), 2)
        assert 0 <= candidate.total <= 100
    totals = {c.cleaner_id: c.total for c in result.candidates}
    assert totals == {2: 80, 3: 64, 4: 64, 5: 65, 6: 65, 7: 60, 8: 60}


def test_ac20_order_and_tiebreakers() -> None:
    selection, estimator = _ranking_input()

    result = rank_candidates(selection, estimator)

    # 6 before 5: shorter travel. 4 before 3: smaller lateness. 7 before 8: smaller id.
    assert [c.cleaner_id for c in result.candidates] == [2, 6, 5, 4, 3, 7, 8]
    assert result.excluded == ()
    assert result.job_id == selection.job.id


def test_ac21_same_input_same_output() -> None:
    selection, estimator = _ranking_input()
    config = SelectionConfig(max_travel_min=30)  # some excluded, some candidates

    first = rank_candidates(selection, estimator, config)
    second = rank_candidates(selection, estimator, config)

    assert first.candidates and first.excluded
    assert first == second


def test_ac21_config_changes_result() -> None:
    selection, estimator = _ranking_input()

    stricter_travel = rank_candidates(selection, estimator, SelectionConfig(max_travel_min=30))
    lower_familiarity = rank_candidates(selection, estimator, SelectionConfig(familiarity_max=10))

    assert [c.cleaner_id for c in stricter_travel.candidates] == [6, 5, 4, 3, 7, 8]
    assert [(e.cleaner_id, [r.code for r in e.reasons]) for e in stricter_travel.excluded] == [
        (2, [ExclusionCode.TRAVEL])
    ]
    # Cleaner 2 drops from 80 to 60 points and loses the tie to 7 and 8 on travel.
    assert [c.cleaner_id for c in lower_familiarity.candidates] == [6, 5, 4, 3, 7, 8, 2]
    assert lower_familiarity.candidates[-1].total == 60


_FORBIDDEN_IMPORTS = ("sqlalchemy", "fastapi", "app.db", "app.config")


def _imported_modules(path: Path) -> set[str]:
    modules = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


def test_domain_has_no_db_or_http_imports() -> None:
    files = sorted(DOMAIN_DIR.glob("*.py"))

    assert {f.name for f in files} >= {"candidates.py", "feasibility.py", "scoring.py"}
    for path in files:
        for module in _imported_modules(path):
            assert not any(
                module == forbidden or module.startswith(f"{forbidden}.")
                for forbidden in _FORBIDDEN_IMPORTS
            ), f"{path.name} imports {module}"
