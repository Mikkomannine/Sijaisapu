"""AC-8: every test gets its own in-memory database.

Both tests write a row and expect exactly one. They pass in either order only
if the databases are separate.
"""

from sqlalchemy import text
from sqlalchemy.orm import Session


def _write_one_row(session: Session) -> int:
    session.execute(text("CREATE TABLE isolation_probe (id INTEGER PRIMARY KEY)"))
    session.execute(text("INSERT INTO isolation_probe DEFAULT VALUES"))
    session.commit()
    return session.execute(text("SELECT COUNT(*) FROM isolation_probe")).scalar_one()


def test_ac8_db_isolation_first(db_session: Session) -> None:
    assert _write_one_row(db_session) == 1


def test_ac8_db_isolation_second(db_session: Session) -> None:
    assert _write_one_row(db_session) == 1
