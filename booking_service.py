"""Booking/cancellation use cases -- the API layer's business logic, on top
of an in-memory store (same double-booking rule as care-scheduler-db, kept
in sync by hand across the two repos since there's no shared package).
"""

from __future__ import annotations

from models import Appointment
from notifier import Notifier, NullNotifier


class DoubleBookingError(Exception):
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

    def cancel(self, appointment_id: str, cancellation_reason: str) -> Appointment:
        if not cancellation_reason or not cancellation_reason.strip():
            raise ValueError("Cancellation reason is required and cannot be empty")
        if self._is_placeholder(cancellation_reason):
            raise ValueError("Cancellation reason cannot be a placeholder")
        appointment = self._appointments[appointment_id]
        appointment.status = "cancelled"
        appointment.cancellation_reason = cancellation_reason
        self._notifier.appointment_cancelled(appointment_id, appointment.patient_id, cancellation_reason)
        return appointment

    def _is_placeholder(self, reason: str) -> bool:
        cleaned = reason.strip().lower()
        if not cleaned:
            return True
        if not any(c.isalnum() for c in cleaned):
            return True
        placeholders = {
            "placeholder",
            "none",
            "n/a",
            "na",
            "no reason",
            "blank",
            "test",
            "tbd",
            "temp",
            "null",
            "undefined",
        }
        return cleaned in placeholders

    def get(self, appointment_id: str) -> Appointment | None:
        return self._appointments.get(appointment_id)
