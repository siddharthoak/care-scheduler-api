from datetime import datetime

import pytest

from booking_service import BookingService, DoubleBookingError
from models import Appointment
from notifier import Notifier


def _appointment(**overrides):
    defaults = dict(
        appointment_id="a1",
        patient_id="p1",
        provider_id="prov1",
        start_time=datetime(2026, 9, 1, 10, 0),
    )
    defaults.update(overrides)
    return Appointment(**defaults)


class FakeNotifier(Notifier):
    def __init__(self):
        self.booked = []
        self.cancelled = []

    def appointment_booked(self, appointment_id, patient_id):
        self.booked.append((appointment_id, patient_id))

    def appointment_cancelled(self, appointment_id, patient_id, cancellation_reason):
        self.cancelled.append((appointment_id, patient_id, cancellation_reason))


def test_book_notifies():
    notifier = FakeNotifier()
    service = BookingService(notifier=notifier)
    service.book(_appointment())
    assert notifier.booked == [("a1", "p1")]


def test_double_booking_is_rejected():
    service = BookingService()
    service.book(_appointment())
    with pytest.raises(DoubleBookingError):
        service.book(_appointment(appointment_id="a2", patient_id="p2"))


def test_cancel_notifies():
    notifier = FakeNotifier()
    service = BookingService(notifier=notifier)
    service.book(_appointment())
    service.cancel("a1", "patient requested")
    assert notifier.cancelled == [("a1", "p1", "patient requested")]
    appointment = service.get("a1")
    assert appointment.status == "cancelled"
    assert appointment.cancellation_reason == "patient requested"


def test_cancel_requires_non_empty_reason():
    service = BookingService()
    service.book(_appointment())
    with pytest.raises(ValueError):
        service.cancel("a1", "")
    with pytest.raises(ValueError):
        service.cancel("a1", "   ")
