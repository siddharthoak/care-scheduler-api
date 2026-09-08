from datetime import datetime

import pytest

from booking_service import BookingService, DoubleBookingError, ValidationError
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

    def appointment_cancelled(self, appointment_id, patient_id):
        self.cancelled.append((appointment_id, patient_id))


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
    service.cancel("a1", "No longer needed")
    assert notifier.cancelled == [("a1", "p1")]
    assert service.get("a1").status == "cancelled"


def test_cancel_success_echos_and_trims_reason():
    service = BookingService()
    service.book(_appointment())
    
    # Check that it trims whitespace and echoes back the reason
    appointment = service.cancel("a1", "   Schedule conflict   ")
    assert appointment.status == "cancelled"
    assert appointment.cancellation_reason == "Schedule conflict"
    assert service.get("a1").cancellation_reason == "Schedule conflict"


def test_cancel_validation_errors():
    service = BookingService()
    service.book(_appointment())

    # None / non-string validation
    with pytest.raises(ValidationError) as exc:
        service.cancel("a1", None)
    assert "must be a string" in str(exc.value)

    # Empty validation
    with pytest.raises(ValidationError) as exc:
        service.cancel("a1", "")
    assert "cannot be empty" in str(exc.value)

    # Whitespace-only validation
    with pytest.raises(ValidationError) as exc:
        service.cancel("a1", "   \t\n  ")
    assert "cannot be empty" in str(exc.value)

    # Over 200 characters validation
    long_reason = "a" * 201
    with pytest.raises(ValidationError) as exc:
        service.cancel("a1", long_reason)
    assert "cannot exceed 200 characters" in str(exc.value)

    # Exactly 200 characters is allowed
    service.cancel("a1", "a" * 200)
    assert service.get("a1").status == "cancelled"
    assert service.get("a1").cancellation_reason == "a" * 200
