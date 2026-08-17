from datetime import datetime

import pytest

from booking_service import BookingService, DoubleBookingError
from models import Appointment, Provider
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


def test_booking_service_add_and_get_provider():
    service = BookingService()
    p = Provider(provider_id="prov1", name="Dr. Smith", specialties=["Cardiology"])
    service.add_provider(p)
    assert service.get_provider("prov1") == p


def test_booking_service_list_providers_no_filter():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Smith", specialties=["Cardiology"])
    p2 = Provider(provider_id="prov2", name="Dr. Jones", specialties=[])
    service.add_provider(p1)
    service.add_provider(p2)

    # Filter is unset/None/empty
    assert len(service.list_providers()) == 2
    assert len(service.list_providers("")) == 2
    assert len(service.list_providers("   ")) == 2


def test_booking_service_list_providers_by_specialty():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Smith", specialties=["Cardiology"])
    p2 = Provider(provider_id="prov2", name="Dr. Jones", specialties=["Dermatology", "Cardiology"])
    p3 = Provider(provider_id="prov3", name="Dr. NoSpecialty")
    service.add_provider(p1)
    service.add_provider(p2)
    service.add_provider(p3)

    # Filter Cardiology, case-insensitive, stripped whitespace
    results = service.list_providers(" cardiology ")
    assert len(results) == 2
    assert p1 in results
    assert p2 in results
    assert p3 not in results

    # Filter Dermatology
    results_derm = service.list_providers("Dermatology")
    assert len(results_derm) == 1
    assert p2 in results_derm


def test_booking_service_list_providers_empty_state():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Smith", specialties=["Cardiology"])
    service.add_provider(p1)

    # Non-matching specialty should return empty list (not error/fail)
    results = service.list_providers("Neurology")
    assert results == []


def test_booking_service_legacy_specialty_compatibility():
    service = BookingService()
    p = Provider(provider_id="prov1", name="Dr. Smith", specialty="Cardiology")
    service.add_provider(p)

    assert p.specialties == ["Cardiology"]
    results = service.list_providers("Cardiology")
    assert len(results) == 1
    assert results[0] == p
