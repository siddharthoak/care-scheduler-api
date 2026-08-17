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


def test_cancel_requires_non_placeholder_reason():
    service = BookingService()
    service.book(_appointment())
    placeholders = ["placeholder", "none", "n/a", "na", "no reason", "blank", "test", "tbd", "temp", "null", "undefined"]
    for placeholder in placeholders:
        with pytest.raises(ValueError) as excinfo:
            service.cancel("a1", placeholder)
        assert "cannot be a placeholder" in str(excinfo.value)

        # check case-insensitive placeholder
        with pytest.raises(ValueError):
            service.cancel("a1", placeholder.upper())


def test_cancel_requires_non_punctuation_reason():
    service = BookingService()
    service.book(_appointment())
    punctuations = ["-", "...", "???", "!!!", " - - "]
    for punc in punctuations:
        with pytest.raises(ValueError) as excinfo:
            service.cancel("a1", punc)
        assert "cannot be a placeholder" in str(excinfo.value)


def test_cancel_requires_non_placeholder_reason_variations():
    service = BookingService()
    service.book(_appointment())
    with pytest.raises(ValueError):
        service.cancel("a1", "  n/a  ")
    with pytest.raises(ValueError):
        service.cancel("a1", "   NULL   ")


