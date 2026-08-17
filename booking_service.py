"""Booking/cancellation use cases -- the API layer's business logic, on top
of an in-memory store (same double-booking rule as care-scheduler-db, kept
in sync by hand across the two repos since there's no shared package).
"""

from __future__ import annotations

from models import Appointment, Provider
from notifier import Notifier, NullNotifier


class DoubleBookingError(Exception):
    pass


class BookingService:
    def __init__(self, notifier: Notifier | None = None) -> None:
        self._appointments: dict[str, Appointment] = {}
        self._providers: dict[str, Provider] = {}
        self._notifier = notifier or NullNotifier()

    def add_provider(self, provider: Provider) -> Provider:
        self._providers[provider.provider_id] = provider
        return provider

    def get_provider(self, provider_id: str) -> Provider | None:
        return self._providers.get(provider_id)

    def list_providers(self, specialty: str | None = None) -> list[Provider]:
        if not specialty or not specialty.strip():
            return list(self._providers.values())
        target = specialty.lower().strip()
        return [
            p for p in self._providers.values()
            if any(s.lower().strip() == target for s in p.specialties)
        ]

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

    def cancel(self, appointment_id: str) -> Appointment:
        appointment = self._appointments[appointment_id]
        appointment.status = "cancelled"
        self._notifier.appointment_cancelled(appointment_id, appointment.patient_id)
        return appointment

    def get(self, appointment_id: str) -> Appointment | None:
        return self._appointments.get(appointment_id)
