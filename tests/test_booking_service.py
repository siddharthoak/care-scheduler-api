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


def test_add_provider_success():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Bob Jones", specialties=["Pediatrics", "Cardiology"])
    service.add_provider(p1)
    
    providers = service.list_providers()
    assert len(providers) == 1
    assert providers[0].name == "Dr. Bob Jones"
    assert "Pediatrics" in providers[0].specialties


def test_add_provider_validation():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Bob Jones")
    with pytest.raises(ValueError) as exc:
        service.add_provider(p1)
    assert "one or more specialties" in str(exc.value)


def test_list_providers_unfiltered_includes_existing():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Bob Jones", specialties=["Pediatrics"])
    service.add_provider(p1)

    # Bypass validation to simulate an existing legacy provider record with no specialty
    p_legacy = Provider(provider_id="prov_legacy", name="Dr. Legacy")
    service._providers[p_legacy.provider_id] = p_legacy

    providers = service.list_providers()
    assert len(providers) == 2
    assert any(p.provider_id == "prov1" for p in providers)
    assert any(p.provider_id == "prov_legacy" for p in providers)


def test_list_providers_filtered_case_insensitive():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Alice Smith", specialties=["Cardiology"])
    p2 = Provider(provider_id="prov2", name="Dr. Bob Jones", specialties=["Pediatrics"])
    p3 = Provider(provider_id="prov3", name="Dr. Charlie Brown", specialties=["Cardiology", "Neurology"])
    service.add_provider(p1)
    service.add_provider(p2)
    service.add_provider(p3)

    # Filter by "Cardiology" with case-insensitivity
    results = service.list_providers(specialty="cardiology")
    assert len(results) == 2
    assert any(p.provider_id == "prov1" for p in results)
    assert any(p.provider_id == "prov3" for p in results)


def test_list_providers_empty_state_no_error():
    service = BookingService()
    p1 = Provider(provider_id="prov1", name="Dr. Alice Smith", specialties=["Cardiology"])
    service.add_provider(p1)

    # Filtering by a specialty with no matches must return an empty list, not an error
    results = service.list_providers(specialty="Dermatology")
    assert results == []

