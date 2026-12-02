"""Domain enums shared by pure domain logic and the database models."""

from enum import StrEnum


class JobStatus(StrEnum):
    SCHEDULED = "SCHEDULED"
    NEEDS_ACTION = "NEEDS_ACTION"
    REASSIGNED = "REASSIGNED"
    RESCHEDULED = "RESCHEDULED"
    CANCELLED_COMPANY = "CANCELLED_COMPANY"
    DONE = "DONE"


class AccessType(StrEnum):
    CUSTOMER_OPENS = "CUSTOMER_OPENS"
    KEY_OFFICE = "KEY_OFFICE"
    KEY_WITH_CLEANER = "KEY_WITH_CLEANER"
    KEYBOX = "KEYBOX"


class RecipientType(StrEnum):
    CUSTOMER = "CUSTOMER"
    CLEANER = "CLEANER"
