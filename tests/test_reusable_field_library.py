import threading
import unittest
import uuid

from python_app.core.form_builder_engine import FormBuilderEngine


class InMemoryDatabase:
    def __init__(self):
        self._lock = threading.RLock()
        self._data = {"tables": {}}

    def save(self):
        return None


class TestReusableFieldLibrary(unittest.TestCase):
    def setUp(self):
        self.db = InMemoryDatabase()
        FormBuilderEngine.ensure_seeded(self.db)

    def test_template_can_be_assigned_to_multiple_forms(self):
        suffix = uuid.uuid4().hex[:8]
        template, message = FormBuilderEngine.create_field_library_item(
            self.db,
            {
                "fieldLabel": "Alternate Mobile " + suffix,
                "fieldKey": "alternate_mobile_" + suffix,
                "fieldType": "phone",
                "description": "Secondary contact number"
            }
        )
        self.assertIsNotNone(template, message)

        patient = FormBuilderEngine.get_form_detail(self.db, "patient_form")
        supplier = FormBuilderEngine.get_form_detail(self.db, "supplier_form")
        patient_section = patient["sections"][0]["id"]
        supplier_section = supplier["sections"][0]["id"]

        patient_field, patient_message = FormBuilderEngine.assign_library_field(
            self.db, "patient_form", template["id"], patient_section,
            overrides={"isRequired": True, "isVisible": True}
        )
        supplier_field, supplier_message = FormBuilderEngine.assign_library_field(
            self.db, "supplier_form", template["id"], supplier_section,
            overrides={"isRequired": False, "isVisible": False}
        )

        self.assertIsNotNone(patient_field, patient_message)
        self.assertIsNotNone(supplier_field, supplier_message)
        self.assertEqual(patient_field["libraryFieldId"], template["id"])
        self.assertEqual(supplier_field["libraryFieldId"], template["id"])
        self.assertTrue(patient_field["isRequired"])
        self.assertFalse(supplier_field["isRequired"])
        self.assertTrue(patient_field["isVisible"])
        self.assertFalse(supplier_field["isVisible"])

    def test_duplicate_assignment_to_same_form_is_rejected(self):
        template, message = FormBuilderEngine.create_field_library_item(
            self.db,
            {
                "fieldLabel": "Emergency Contact " + uuid.uuid4().hex[:6],
                "fieldKey": "emergency_contact_" + uuid.uuid4().hex[:6],
                "fieldType": "phone"
            }
        )
        self.assertIsNotNone(template, message)
        detail = FormBuilderEngine.get_form_detail(self.db, "patient_form")
        section_id = detail["sections"][0]["id"]
        first, first_message = FormBuilderEngine.assign_library_field(
            self.db, "patient_form", template["id"], section_id
        )
        second, second_message = FormBuilderEngine.assign_library_field(
            self.db, "patient_form", template["id"], section_id
        )
        self.assertIsNotNone(first, first_message)
        self.assertIsNone(second)
        self.assertIn("already assigned", second_message.lower())


if __name__ == "__main__":
    unittest.main()
