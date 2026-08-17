"""The API's view of the notification service (care-scheduler-notify) --
a small interface, not an HTTP client, so this repo's own tests don't need
that service running. A real deployment wires a real HTTP-backed Notifier
here; tests use NullNotifier or a fake.
"""

from __future__ import annotations

from typing import Protocol


class Notifier(Protocol):
    def appointment_booked(self, appointment_id: str, patient_id: str) -> None: ...
    def appointment_cancelled(self, appointment_id: str, patient_id: str, cancellation_reason: str) -> None: ...


class NullNotifier:
    """Default notifier: does nothing. A real deployment replaces this with
    one that calls care-scheduler-notify's API.
    """

    def appointment_booked(self, appointment_id: str, patient_id: str) -> None:
        pass

    def appointment_cancelled(self, appointment_id: str, patient_id: str, cancellation_reason: str) -> None:
        pass
