from __future__ import annotations

# The data of the app, shared by the API, the agent and the storage.
# Plain dataclasses and enums: no SQL and no JSON here.
from dataclasses import dataclass
from enum import Enum


class Status(Enum):
    PENDING = "pending"
    DONE = "done"


@dataclass
class Goal:
    id: int
    domain: str
    description: str


@dataclass
class Action:
    id: int
    domain: str
    description: str
    duration_minutes: int
    status: Status
