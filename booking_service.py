"""Booking/cancellation use cases -- the API layer's business logic, on top
of an in-memory store (same double-booking rule as care-scheduler-db, kept
in sync by hand across the two repos since there's no shared package).
"""

from __future__ import annotations

from models import Appointment
from notifier import Notifier, NullNotifier


class DoubleBookingError(Exception):
    pass


class CancellationReasonError(ValueError):
    pass


class BookingService:
    def __init__(self, notifier: Notifier | None = None) -> None:
        self._appointments: dict[str, Appointment] = {}
        self._notifier = notifier or NullNotifier()

    def book(self, appointment: Appointment) -> Appointment:
        for existing in self._appointments.values():
            if (
                existing.provider_id == appointment.provider_id
                and existing.start_time == appointment.start_time
                and existing.status == "scheduled"
            ):
                raise DoubleBookingError(
                    f"Provider {appointment.provider_id} already has an active "
                    f"appointment at {appointment.start_time}"
                )
        self._appointments[appointment.appointment_id] = appointment
        self._notifier.appointment_booked(appointment.appointment_id, appointment.patient_id)
        return appointment

    def cancel(self, appointment_id: str, reason: str) -> Appointment:
        if reason is None:
            raise CancellationReasonError("Cancellation reason is required.")
        if not isinstance(reason, str):
            raise CancellationReasonError("Cancellation reason must be a string.")

        trimmed_reason = reason.strip()
        if len(trimmed_reason) < 1:
            raise CancellationReasonError("Cancellation reason cannot be empty.")
        if len(trimmed_reason) > 200:
            raise CancellationReasonError("Cancellation reason cannot be over 200 characters.")

        appointment = self._appointments[appointment_id]
        appointment.status = "cancelled"
        appointment.cancellation_reason = trimmed_reason
        self._notifier.appointment_cancelled(appointment_id, appointment.patient_id)
        return appointment

    def get(self, appointment_id: str) -> Appointment | None:
        return self._appointments.get(appointment_id)
