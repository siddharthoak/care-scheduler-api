"""Appointment domain models, as the API layer sees them.

Deliberately its own copy, matching care-scheduler-db's shape, rather than
an import across repos (these are separate deployable services, not
packages published to a shared registry) -- a schema change is a
coordinated edit across both repos, not an automatic one.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Provider:
    provider_id: str
    name: str
    specialties: list[str] = field(default_factory=list)


@dataclass
class Appointment:
    appointment_id: str
    patient_id: str
    provider_id: str
    start_time: datetime
    status: str = "scheduled"  # "scheduled" | "completed" | "cancelled"
    reason_for_visit: str = ""
