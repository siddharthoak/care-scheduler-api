"""Booking/cancellation use cases -- the API layer's business logic, on top
of an in-memory store (same double-booking rule as care-scheduler-db, kept
in sync by hand across the two repos since there's no shared package).
"""

from __future__ import annotations

from models import Appointment
from notifier import Notifier, NullNotifier


class DoubleBookingError(Exception):
    pass


class SameDayDuplicateWarning(Exception):
    pass


class BookingService:
    def __init__(self, notifier: Notifier | None = None) -> None:
        self._appointments: dict[str, Appointment] = {}
        self._notifier = notifier or NullNotifier()

    def book(self, appointment: Appointment, ignore_warnings: bool = False) -> Appointment:
        # First check the same-slot double-booking hard block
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

        # Then check for same-day duplicate booking later that day (warn)
        if not ignore_warnings:
            for existing in self._appointments.values():
                if (
                    existing.patient_id == appointment.patient_id
                    and existing.provider_id == appointment.provider_id
                    and existing.status == "scheduled"
                    and existing.start_time.date() == appointment.start_time.date()
                    and existing.start_time > appointment.start_time
                ):
                    raise SameDayDuplicateWarning(
                        f"Patient {appointment.patient_id} already has an active "
                        f"appointment with Provider {appointment.provider_id} "
                        f"later that day at {existing.start_time}"
                    )

        self._appointments[appointment.appointment_id] = appointment
        self._notifier.appointment_booked(appointment.appointment_id, appointment.patient_id)
        return appointment

    def cancel(self, appointment_id: str) -> Appointment:
        appointment = self._appointments[appointment_id]
        appointment.status = "cancelled"
        self._notifier.appointment_cancelled(appointment_id, appointment.patient_id)
        return appointment

    def get(self, appointment_id: str) -> Appointment | None:
        return self._appointments.get(appointment_id)
