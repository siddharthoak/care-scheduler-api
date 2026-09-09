from datetime import datetime

import pytest

from booking_service import BookingService, DoubleBookingError, SameDayDuplicateWarning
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
    service.cancel("a1")
    assert notifier.cancelled == [("a1", "p1")]
    assert service.get("a1").status == "cancelled"


def test_same_day_duplicate_raises_warning_if_existing_is_later():
    service = BookingService()
    # Book an appointment later that day
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 14, 0)))
    # Attempt to book an appointment earlier on the same day for same patient/provider
    with pytest.raises(SameDayDuplicateWarning):
        service.book(_appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 10, 0)))


def test_same_day_duplicate_warning_can_be_ignored():
    notifier = FakeNotifier()
    service = BookingService(notifier=notifier)
    # Book an appointment later that day
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 14, 0)))
    # Book an appointment earlier on the same day, ignoring warnings
    service.book(
        _appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 10, 0)),
        ignore_warnings=True,
    )
    assert service.get("a2") is not None
    assert notifier.booked == [("a1", "p1"), ("a2", "p1")]


def test_no_warning_if_existing_is_earlier():
    service = BookingService()
    # Book an appointment earlier that day
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 10, 0)))
    # Attempt to book an appointment later on the same day (should succeed without warning)
    service.book(_appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 14, 0)))
    assert service.get("a2") is not None


def test_no_warning_if_existing_is_cancelled():
    service = BookingService()
    # Book and cancel an appointment later that day
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 14, 0)))
    service.cancel("a1")
    # Attempt to book an appointment earlier on the same day (should succeed since existing is cancelled)
    service.book(_appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 10, 0)))
    assert service.get("a2") is not None


def test_no_warning_if_different_provider():
    service = BookingService()
    # Book an appointment later that day with prov2
    service.book(_appointment(appointment_id="a1", provider_id="prov2", start_time=datetime(2026, 9, 1, 14, 0)))
    # Attempt to book with prov1 (should succeed since provider is different)
    service.book(_appointment(appointment_id="a2", provider_id="prov1", start_time=datetime(2026, 9, 1, 10, 0)))
    assert service.get("a2") is not None


def test_no_warning_if_different_patient():
    service = BookingService()
    # Book an appointment later that day for patient p2
    service.book(_appointment(appointment_id="a1", patient_id="p2", start_time=datetime(2026, 9, 1, 14, 0)))
    # Attempt to book for patient p1 (should succeed since patient is different)
    service.book(_appointment(appointment_id="a2", patient_id="p1", start_time=datetime(2026, 9, 1, 10, 0)))
    assert service.get("a2") is not None


def test_no_warning_if_different_day():
    service = BookingService()
    # Book an appointment later in the day on Sep 2
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 2, 14, 0)))
    # Attempt to book on Sep 1 at an earlier time of day (should succeed since days are different)
    service.book(_appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 10, 0)))
    assert service.get("a2") is not None


def test_exact_double_booking_remains_rejected_even_when_ignoring_warnings():
    service = BookingService()
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 10, 0)))
    # Even with ignore_warnings=True, same slot booking should still raise DoubleBookingError
    with pytest.raises(DoubleBookingError):
        service.book(
            _appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 10, 0)),
            ignore_warnings=True,
        )

