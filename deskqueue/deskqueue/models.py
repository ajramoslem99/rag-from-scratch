from dataclasses import dataclass
from enum import StrEnum


class Status(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


class Priority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


@dataclass(frozen=True, slots=True)
class Ticket:
    id: int
    title: str
    description: str
    priority: Priority
    status: Status
    created_at: str
    updated_at: str


@dataclass(frozen=True, slots=True)
class Activity:
    kind: str
    detail: str
    created_at: str
