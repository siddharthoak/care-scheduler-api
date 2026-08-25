from datetime import datetime

import pytest

from booking_service import BookingService, DoubleBookingError, CancellationReasonError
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


def test_cancel_valid_reason_echoed_and_trimmed():
    service = BookingService()
    service.book(_appointment())
    appointment = service.cancel("a1", "  Scheduling conflict  ")
    assert appointment.status == "cancelled"
    assert appointment.cancellation_reason == "Scheduling conflict"


def test_cancel_none_reason_rejected():
    service = BookingService()
    service.book(_appointment())
    with pytest.raises(CancellationReasonError) as exc_info:
        service.cancel("a1", None)
    assert "required" in str(exc_info.value) or "string" in str(exc_info.value)


def test_cancel_non_string_reason_rejected():
    service = BookingService()
    service.book(_appointment())
    with pytest.raises(CancellationReasonError) as exc_info:
        service.cancel("a1", 123)  # type: ignore
    assert "string" in str(exc_info.value)


def test_cancel_empty_reason_rejected():
    service = BookingService()
    service.book(_appointment())
    with pytest.raises(CancellationReasonError) as exc_info:
        service.cancel("a1", "")
    assert "empty" in str(exc_info.value)


def test_cancel_whitespace_only_reason_rejected():
    service = BookingService()
    service.book(_appointment())
    with pytest.raises(CancellationReasonError) as exc_info:
        service.cancel("a1", "   ")
    assert "empty" in str(exc_info.value)


def test_cancel_too_long_reason_rejected():
    service = BookingService()
    service.book(_appointment())
    too_long_reason = "x" * 201
    with pytest.raises(CancellationReasonError) as exc_info:
        service.cancel("a1", too_long_reason)
    assert "over 200 characters" in str(exc_info.value)


def test_cancel_trimmed_too_long_reason_rejected():
    service = BookingService()
    service.book(_appointment())
    # 201 characters after strip
    too_long_reason = "  " + ("x" * 201) + "  "
    with pytest.raises(CancellationReasonError) as exc_info:
        service.cancel("a1", too_long_reason)
    assert "over 200 characters" in str(exc_info.value)

