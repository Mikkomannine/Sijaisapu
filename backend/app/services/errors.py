"""Errors of the job actions (spec 004). The API turns them into responses."""

from app.domain.assignment import JobErrorCode


class JobError(Exception):
    """A broken rule of a job action. `message` is Finnish and shown to the user as is."""

    def __init__(self, code: JobErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
