# -*- coding: utf-8 -*-
import os
import shutil
import tempfile
import unittest
from fastapi.testclient import TestClient

import backend.settings_manager as sm_mod
from backend.auth import create_user_session_token
from backend.billing_opening_policy import (
    resolve_user_billing_opening_policy,
    validate_billing_opening_update,
)
from backend.main import app
from backend.settings_manager import SettingsManager
from python_app.core.database import JSONDatabase
from python_app.core.models import User


class TestBillingOpeningMethods(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(self.test_dir, "data")
        os.makedirs(self.data_dir, exist_ok=True)

        # Isolate JSONDatabase
        self._orig_data_dir = JSONDatabase._active_data_dir
        JSONDatabase._instance = None
        JSONDatabase._active_data_dir = self.data_dir
        self.db = JSONDatabase()

        # Isolate SettingsManager
        self._orig_settings_file = sm_mod.SETTINGS_FILE
        sm_mod.SETTINGS_FILE = os.path.join(self.data_dir, "app_settings.json")
        SettingsManager._instance = None
        self.sm = SettingsManager()
        self.sm.load()

        # Seed users for ADMIN, CASHIER, PHARMACIST
        self.admin_user = User(
            id="usr_admin_test",
            username="admin_test",
            passwordHash="hash",
            fullName="Admin Tester",
            role="ADMIN",
            isActive=True,
        )
        self.cashier_user = User(
            id="usr_cashier_test",
            username="cashier_test",
            passwordHash="hash",
            fullName="Cashier Tester",
            role="CASHIER",
            isActive=True,
        )
        self.pharmacist_user = User(
            id="usr_pharm_test",
            username="pharm_test",
            passwordHash="hash",
            fullName="Pharmacist Tester",
            role="PHARMACIST",
            isActive=True,
        )
        self.viewer_user = User(
            id="usr_viewer_test",
            username="viewer_test",
            passwordHash="hash",
            fullName="Reports Viewer",
            role="REPORTS_VIEWER",
            isActive=True,
        )

        # Seed customer, medicine, batch
        with self.db._lock:
            tables = self.db._data.setdefault("tables", {})
            tables["users"] = [
                self.admin_user.to_dict(),
                self.cashier_user.to_dict(),
                self.pharmacist_user.to_dict(),
                self.viewer_user.to_dict(),
            ]
            tables["customers"] = [
                {
                    "_id": "cust_uuid_1",
                    "id": "CUST-0001",
                    "customerId": "CUST-0001",
                    "patientId": "CUST-0001",
                    "name": "Asha Patil",
                    "mobile": "9876543210",
                    "phone": "9876543210",
                    "gender": "Female",
                    "age": 34,
                    "status": "ACTIVE",
                }
            ]
            tables["medicines"] = [
                {
                    "_id": "med_uuid_1",
                    "id": "MED-0001",
                    "medicineId": "MED-0001",
                    "name": "Paracetamol 500mg",
                    "genericName": "Acetaminophen",
                    "totalStock": 100,
                    "stock": 100,
                    "mrp": 3500,
                    "sellingPrice": 3000,
                    "gstRate": 12.0,
                }
            ]
            tables["medicine_batches"] = [
                {
                    "_id": "bat_uuid_1",
                    "id": "BAT-0001",
                    "medicineId": "MED-0001",
                    "batchNumber": "PCM-101",
                    "expiryDate": "2028-12-31",
                    "quantity": "100",
                    "mrp": "3500",
                    "sellingPrice": "3000",
                }
            ]
            self.db.save()

        self.admin_token = create_user_session_token(self.admin_user)
        self.cashier_token = create_user_session_token(self.cashier_user)
        self.pharmacist_token = create_user_session_token(self.pharmacist_user)
        self.client = TestClient(app)

    def tearDown(self):
        JSONDatabase._instance = None
        JSONDatabase._active_data_dir = self._orig_data_dir
        sm_mod.SETTINGS_FILE = self._orig_settings_file
        SettingsManager._instance = None
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_validation_rejects_disabled_default_and_bad_order(self):
        with self.assertRaises(ValueError):
            validate_billing_opening_update({
                "methods": {
                    "direct_billing": {"enabled": False, "order": 1},
                    "patient_first": {"enabled": True, "order": 2},
                    "billing_dashboard": {"enabled": True, "order": 3},
                },
                "defaultMethod": "direct_billing",
                "methodOrder": ["direct_billing", "patient_first", "billing_dashboard"],
            })

        with self.assertRaises(ValueError):
            validate_billing_opening_update({
                "methodOrder": ["direct_billing", "patient_first"],
            })

        with self.assertRaises(ValueError):
            validate_billing_opening_update({
                "methods": {
                    "direct_billing": {"enabled": True, "order": 1},
                    "patient_first": {"enabled": True, "order": 2},
                    "billing_dashboard": {"enabled": True, "order": 3},
                },
                "rolePolicies": {
                    "CASHIER": {
                        "useGlobal": False,
                        "allowedMethods": ["patient_first"],
                        "defaultMethod": "direct_billing",
                    }
                },
            }, known_role_ids=["ADMIN", "CASHIER"])

    def test_single_enabled_method_opens_directly(self):
        cfg = validate_billing_opening_update({
            "methods": {
                "direct_billing": {"enabled": False, "order": 1},
                "patient_first": {"enabled": True, "order": 2},
                "billing_dashboard": {"enabled": False, "order": 3},
            },
            "defaultMethod": None,
            "methodOrder": ["direct_billing", "patient_first", "billing_dashboard"],
        })
        self.sm._settings["billingOpening"] = cfg
        self.sm.save()

        policy = resolve_user_billing_opening_policy(
            self.db,
            self.sm,
            {"userId": self.cashier_user.id, "role": "CASHIER", "isActive": True},
        )
        self.assertEqual(policy["resolution"], "direct")
        self.assertEqual(policy["targetMethod"], "patient_first")
        self.assertFalse(policy["showSelector"])

    def test_multiple_enabled_without_default_shows_selector_in_custom_order(self):
        cfg = validate_billing_opening_update({
            "methods": {
                "direct_billing": {"enabled": True, "order": 2},
                "patient_first": {"enabled": True, "order": 3},
                "billing_dashboard": {"enabled": True, "order": 1},
            },
            "defaultMethod": None,
            "methodOrder": ["billing_dashboard", "direct_billing", "patient_first"],
        })
        self.sm._settings["billingOpening"] = cfg
        self.sm.save()

        policy = resolve_user_billing_opening_policy(
            self.db,
            self.sm,
            {"userId": self.pharmacist_user.id, "role": "PHARMACIST", "isActive": True},
        )
        self.assertEqual(policy["resolution"], "selector")
        self.assertTrue(policy["showSelector"])
        self.assertIsNone(policy["targetMethod"])
        self.assertEqual(
            policy["allowedMethods"],
            ["billing_dashboard", "direct_billing", "patient_first"],
        )

    def test_role_specific_policies_and_backend_enforcement(self):
        # Non-admin cannot modify admin billing opening config
        r_forbidden = self.client.put(
            "/api/settings/billing-opening",
            headers={"Authorization": f"Bearer {self.cashier_token}"},
            json={"config": {"defaultMethod": "patient_first"}},
        )
        self.assertEqual(r_forbidden.status_code, 403)

        # Admin configures:
        # - Global: all 3 enabled, default direct_billing
        # - CASHIER: only patient_first allowed
        # - PHARMACIST: patient_first + billing_dashboard allowed, default billing_dashboard
        admin_payload = {
            "config": {
                "methods": {
                    "direct_billing": {"enabled": True, "order": 1},
                    "patient_first": {"enabled": True, "order": 2},
                    "billing_dashboard": {"enabled": True, "order": 3},
                },
                "defaultMethod": "direct_billing",
                "methodOrder": ["direct_billing", "patient_first", "billing_dashboard"],
                "rolePolicies": {
                    "CASHIER": {
                        "useGlobal": False,
                        "allowedMethods": ["patient_first"],
                        "defaultMethod": "patient_first",
                        "methodOrder": ["patient_first", "direct_billing", "billing_dashboard"],
                    },
                    "PHARMACIST": {
                        "useGlobal": False,
                        "allowedMethods": ["billing_dashboard", "patient_first"],
                        "defaultMethod": "billing_dashboard",
                        "methodOrder": ["billing_dashboard", "patient_first", "direct_billing"],
                    },
                },
            }
        }
        r_save = self.client.put(
            "/api/settings/billing-opening",
            headers={"Authorization": f"Bearer {self.admin_token}"},
            json=admin_payload,
        )
        self.assertEqual(r_save.status_code, 200, r_save.text)

        # Cashier sees only patient_first
        r_cashier_cfg = self.client.get(
            "/api/sales/opening-config",
            headers={"Authorization": f"Bearer {self.cashier_token}"},
        )
        self.assertEqual(r_cashier_cfg.status_code, 200)
        c_policy = r_cashier_cfg.json()["policy"]
        self.assertEqual(c_policy["resolution"], "direct")
        self.assertEqual(c_policy["targetMethod"], "patient_first")
        self.assertEqual(c_policy["allowedMethods"], ["patient_first"])

        # Pharmacist sees billing_dashboard default and 2 methods
        r_pharm_cfg = self.client.get(
            "/api/sales/opening-config",
            headers={"Authorization": f"Bearer {self.pharmacist_token}"},
        )
        self.assertEqual(r_pharm_cfg.status_code, 200)
        p_policy = r_pharm_cfg.json()["policy"]
        self.assertEqual(p_policy["resolution"], "direct")
        self.assertEqual(p_policy["targetMethod"], "billing_dashboard")
        self.assertEqual(p_policy["allowedMethods"], ["billing_dashboard", "patient_first"])

        # Cashier attempting to authorize direct_billing is rejected with 403 + audit log
        r_auth_denied = self.client.post(
            "/api/sales/opening-methods/direct_billing/authorize",
            headers={"Authorization": f"Bearer {self.cashier_token}"},
        )
        self.assertEqual(r_auth_denied.status_code, 403)
        audit_logs = self.db._data.get("tables", {}).get("authorization_audit_logs", [])
        self.assertTrue(any(a.get("action") == "UNAUTHORIZED_BILLING_METHOD_ACCESS" for a in audit_logs))

        # Cashier attempting to POST /api/sales with direct_billing is rejected (403)
        sale_item = {
            "medicineId": "MED-0001",
            "medicineName": "Paracetamol 500mg",
            "batchNumber": "PCM-101",
            "batchId": "BAT-0001",
            "expiryDate": "2028-12-31",
            "quantity": 1,
            "unitPrice": 30.0,
            "mrp": 35.0,
            "gstRate": 12.0,
        }
        r_sale_denied = self.client.post(
            "/api/sales",
            headers={"Authorization": f"Bearer {self.cashier_token}"},
            json={
                "openingMethod": "direct_billing",
                "customerName": "Walk-in Customer",
                "patientType": "WALK_IN",
                "items": [sale_item],
            },
        )
        self.assertEqual(r_sale_denied.status_code, 403)

        # Cashier attempting patient_first without patient is rejected (400)
        r_sale_no_patient = self.client.post(
            "/api/sales",
            headers={"Authorization": f"Bearer {self.cashier_token}"},
            json={
                "openingMethod": "patient_first",
                "customerName": "Walk-in Customer",
                "patientType": "WALK_IN",
                "items": [sale_item],
            },
        )
        self.assertEqual(r_sale_no_patient.status_code, 400)

        # Cashier with valid patient under patient_first succeeds (200)
        r_sale_ok = self.client.post(
            "/api/sales",
            headers={"Authorization": f"Bearer {self.cashier_token}"},
            json={
                "openingMethod": "patient_first",
                "customerId": "CUST-0001",
                "patientId": "CUST-0001",
                "customerName": "Asha Patil",
                "patientType": "REGISTERED",
                "items": [sale_item],
            },
        )
        self.assertEqual(r_sale_ok.status_code, 200, r_sale_ok.text)
        self.assertTrue(r_sale_ok.json()["success"])

        # Historical bills remain accessible via GET /api/sales
        r_hist = self.client.get(
            "/api/sales",
            headers={"Authorization": f"Bearer {self.cashier_token}"},
        )
        self.assertEqual(r_hist.status_code, 200)
        self.assertGreaterEqual(len(r_hist.json().get("bills", r_hist.json().get("sales", []))), 1)


if __name__ == "__main__":
    unittest.main()
