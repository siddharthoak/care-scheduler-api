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


def test_same_day_duplicate_warning_raised():
    service = BookingService()
    # Existing active appointment with prov1 for patient p1 at 2:00 PM
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 14, 0)))
    
    # Try to book a new appointment at 10:00 AM on the same day for same provider/patient
    with pytest.raises(SameDayDuplicateWarning):
        service.book(_appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 10, 0)))


def test_same_day_duplicate_warning_can_be_ignored():
    service = BookingService()
    # Existing active appointment with prov1 for patient p1 at 2:00 PM
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 14, 0)))
    
    # Try to book with ignore_warnings=True
    new_appt = _appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 10, 0))
    booked = service.book(new_appt, ignore_warnings=True)
    assert booked.appointment_id == "a2"
    assert service.get("a2") is not None


def test_no_warning_if_existing_appointment_is_earlier():
    service = BookingService()
    # Existing active appointment with prov1 for patient p1 at 10:00 AM
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 10, 0)))
    
    # Try to book a new appointment at 2:00 PM on the same day (no warning expected)
    new_appt = _appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 14, 0))
    booked = service.book(new_appt)
    assert booked.appointment_id == "a2"


def test_no_warning_if_existing_appointment_is_different_day():
    service = BookingService()
    # Existing active appointment on Sept 2nd
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 2, 14, 0)))
    
    # Try to book on Sept 1st (no warning expected)
    new_appt = _appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 14, 0))
    booked = service.book(new_appt)
    assert booked.appointment_id == "a2"


def test_no_warning_if_existing_appointment_is_cancelled():
    service = BookingService()
    # Existing cancelled appointment later the same day
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 14, 0)))
    service.cancel("a1")
    
    # Try to book at 10:00 AM (no warning expected)
    new_appt = _appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 10, 0))
    booked = service.book(new_appt)
    assert booked.appointment_id == "a2"


def test_no_warning_if_different_provider():
    service = BookingService()
    # Existing active appointment with prov2 later the same day
    service.book(_appointment(appointment_id="a1", provider_id="prov2", start_time=datetime(2026, 9, 1, 14, 0)))
    
    # Try to book with prov1 (no warning expected)
    new_appt = _appointment(appointment_id="a2", provider_id="prov1", start_time=datetime(2026, 9, 1, 10, 0))
    booked = service.book(new_appt)
    assert booked.appointment_id == "a2"


def test_double_booking_rejected_even_if_warning_ignored():
    service = BookingService()
    # Existing active appointment at 10:00 AM
    service.book(_appointment(appointment_id="a1", start_time=datetime(2026, 9, 1, 10, 0)))
    
    # Try to double book at 10:00 AM with ignore_warnings=True
    with pytest.raises(DoubleBookingError):
        service.book(_appointment(appointment_id="a2", start_time=datetime(2026, 9, 1, 10, 0)), ignore_warnings=True)


def test_same_day_duplicate_warning_message_content():
    service = BookingService()
    # Existing active appointment with prov1 for patient p1 at 2:00 PM
    service.book(_appointment(appointment_id="a1", patient_id="p1", provider_id="prov1", start_time=datetime(2026, 9, 1, 14, 0)))
    
    # Try to book a new appointment at 10:00 AM on the same day (should raise warning)
    with pytest.raises(SameDayDuplicateWarning) as exc_info:
        service.book(_appointment(appointment_id="a2", patient_id="p1", provider_id="prov1", start_time=datetime(2026, 9, 1, 10, 0)))
    
    # Verify that the warning message contains the correct details for patient presentation
    assert "Patient p1 already has an active appointment with provider prov1 later on the same day" in str(exc_info.value)
    assert "2026-09-01" in str(exc_info.value)

