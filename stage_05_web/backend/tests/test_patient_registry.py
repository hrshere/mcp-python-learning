import unittest
from concurrent.futures import ThreadPoolExecutor

from pydantic import ValidationError

from stage_05_web.backend.app.models import PatientCreate
from stage_05_web.backend.app.patient_registry import DuplicatePatientNumber, InMemoryPatients


class PatientRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = InMemoryPatients()

    def test_scoped_search_normalization_and_copy(self):
        request = PatientCreate(display_name="  Fictional Cedar  ", local_patient_number="  DEMO-42 ")
        patient = self.registry.create("one", request)
        self.assertEqual(patient.display_name, "Fictional Cedar")
        self.assertEqual(patient.local_patient_number, "DEMO-42")
        self.assertEqual(self.registry.list("one", " cedar ")[0].id, patient.id)
        self.assertEqual(self.registry.list("one", "demo-42")[0].id, patient.id)
        self.assertEqual(self.registry.list("two", "cedar"), [])
        self.assertIsNone(self.registry.get("two", patient.id))
        patient.display_name = "Changed outside repository"
        self.assertEqual(self.registry.get("one", patient.id).display_name, "Fictional Cedar")
        with self.assertRaises(DuplicatePatientNumber):
            self.registry.create("one", PatientCreate(display_name="Other", local_patient_number="demo-42"))
        self.assertNotEqual(self.registry.create("two", request).id, patient.id)

    def test_concurrent_duplicate_registration_is_atomic(self):
        request = PatientCreate(display_name="Fictional", local_patient_number="DEMO-1")

        def register(_):
            try:
                return self.registry.create("one", request).id
            except DuplicatePatientNumber:
                return None

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(register, range(24)))
        self.assertEqual(sum(result is not None for result in results), 1)
        self.assertEqual(len(self.registry.list("one")), 1)

    def test_iso_dates_and_field_bounds(self):
        base = {"display_name": "Fictional", "local_patient_number": "DEMO"}
        self.assertIsNone(PatientCreate(**base).date_of_birth)
        self.assertEqual(PatientCreate(**base, date_of_birth="2000-02-29").date_of_birth.isoformat(), "2000-02-29")
        for update in (
            {"date_of_birth": "2001-02-29"}, {"date_of_birth": "20000229"},
            {"date_of_birth": 123456}, {"display_name": ""}, {"display_name": "x" * 121},
            {"date_of_birth": "9999-01-01"},
            {"local_patient_number": " "}, {"local_patient_number": "x" * 65},
            {"workspace_id": "other"},
        ):
            with self.subTest(update=update), self.assertRaises(ValidationError):
                PatientCreate(**{**base, **update})


if __name__ == "__main__":
    unittest.main()
