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
    p1 = Provider(provider_id="prov1", name="Dr. Smith", specialties=["cardiology", "neurology"])
    service.add_provider(p1)
    retrieved = service.get_provider("prov1")
    assert retrieved is not None
    assert retrieved.name == "Dr. Smith"
    assert retrieved.specialties == ["cardiology", "neurology"]


def test_booking_service_list_providers_unfiltered():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Smith", specialties=["cardiology"])
    p2 = Provider(provider_id="prov2", name="Dr. Jones", specialties=[])
    service.add_provider(p1)
    service.add_provider(p2)
    
    # Leaving the filter unset should return all providers, including legacy ones with no specialties
    all_providers = service.list_providers()
    assert len(all_providers) == 2
    assert {p.provider_id for p in all_providers} == {"prov1", "prov2"}


def test_booking_service_list_providers_with_filter():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Smith", specialties=["cardiology"])
    p2 = Provider(provider_id="prov2", name="Dr. Jones", specialties=["dermatology", "pediatrics"])
    p3 = Provider(provider_id="prov3", name="Dr. Taylor", specialties=["cardiology", "dermatology"])
    service.add_provider(p1)
    service.add_provider(p2)
    service.add_provider(p3)
    
    # Filter by cardiology
    cardiologists = service.list_providers(specialty="cardiology")
    assert len(cardiologists) == 2
    assert {p.provider_id for p in cardiologists} == {"prov1", "prov3"}
    
    # Filter by pediatrics
    pediatricians = service.list_providers(specialty="pediatrics")
    assert len(pediatricians) == 1
    assert pediatricians[0].provider_id == "prov2"


def test_booking_service_list_providers_empty_state_no_error():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Smith", specialties=["cardiology"])
    service.add_provider(p1)
    
    # If no provider matches the specialty, return an empty list rather than raising an error
    results = service.list_providers(specialty="neurology")
    assert results == []

