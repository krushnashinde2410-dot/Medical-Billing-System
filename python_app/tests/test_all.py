import unittest
import os
import shutil
import tempfile
from python_app.core.models import (
    Medicine, MedicineBatch, Sale, SaleItem, Customer, Supplier,
    Purchase, Settings, User, parse_money, to_minor_units
)
from python_app.core.database import JSONDatabase
from python_app.core.services import (
    AuthService, BillingService, InventoryService, BackupService, PrinterService
)

class TestMedicalBillingSystem(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.db = JSONDatabase(data_dir=self.test_dir)
        self.db.save()

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)
        JSONDatabase._active_data_dir = "data"
        JSONDatabase(data_dir="data")

    def test_money_parsing(self):
        self.assertEqual(parse_money("32000"), 320.0)
        self.assertEqual(parse_money("3200"), 32.0)
        self.assertEqual(parse_money("3500"), 35.0)
        self.assertEqual(parse_money(320.0), 320.0)
        self.assertEqual(to_minor_units(320.0), "32000")
        self.assertEqual(to_minor_units(32.0), "3200")

    def test_medicine_crud(self):
        med = Medicine(name="Paracetamol 500mg", genericName="Paracetamol", gstRate=12.0)
        saved = self.db.save_medicine(med)
        self.assertTrue(saved.medicineId.startswith("MED"))
        
        fetched = self.db.get_medicine(saved.medicineId)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.name, "Paracetamol 500mg")

    def test_batch_fefo_and_sale(self):
        med = Medicine(name="Amoxicillin 500mg")
        saved_med = self.db.save_medicine(med)

        batch1 = MedicineBatch(
            medicineId=saved_med.medicineId,
            batchNumber="BAT-2027",
            expiryDate="2027-12-31T00:00:00Z",
            quantity=100,
            sellingPrice=50.0,
            mrp=60.0
        )
        self.db.save_batch(batch1)

        batch2 = MedicineBatch(
            medicineId=saved_med.medicineId,
            batchNumber="BAT-2026",
            expiryDate="2026-10-31T00:00:00Z",
            quantity=50,
            sellingPrice=50.0,
            mrp=60.0
        )
        self.db.save_batch(batch2)

        fefo_batches = self.db.get_batches_fefo(saved_med.medicineId)
        self.assertEqual(len(fefo_batches), 2)
        self.assertEqual(fefo_batches[0].batchNumber, "BAT-2026")

        item = SaleItem(
            medicineId=saved_med.medicineId,
            medicineName=saved_med.name,
            batchNumber=fefo_batches[0].batchNumber,
            batchId=fefo_batches[0].id,
            quantity=10,
            unitPrice=50.0,
            mrp=60.0,
            totalAmount=500.0
        )
        sale = Sale(
            items=[item],
            subtotal=500.0,
            grandTotal=500.0,
            paidAmount=500.0,
            paymentMode="CASH"
        )
        saved_sale = BillingService.checkout(sale)
        self.assertTrue(saved_sale.invoiceNumber.startswith("INV-"))

        updated_batches = self.db.get_batches_fefo(saved_med.medicineId)
        self.assertEqual(updated_batches[0].quantity, 40)

    def test_single_master_backup(self):
        backup_dir = os.path.join(self.test_dir, "test_backups")
        success, master_path = BackupService.create_master_backup(backup_dir, mode="TEST")
        self.assertTrue(success)
        self.assertTrue(os.path.exists(master_path))
        self.assertTrue(master_path.endswith("medical_shop_master_backup.json"))

        rep_success, rep_path = BackupService.generate_daily_backup_pdf_report(backup_dir)
        self.assertTrue(rep_success)
        self.assertTrue(os.path.exists(rep_path))

    def test_auth_login(self):
        success, msg, user = AuthService.login("admin", "admin123")
        self.assertTrue(success)
        self.assertIsNotNone(user)
        self.assertEqual(user.username, "admin")

    def test_tax_bifurcation_calculation(self):
        # 12% GST should split into 6% CGST and 6% SGST
        gst_rate = 12.0
        cgst_rate = gst_rate / 2.0
        sgst_rate = gst_rate / 2.0
        taxable_value = 1000.0
        cgst_amount = taxable_value * (cgst_rate / 100.0)
        sgst_amount = taxable_value * (sgst_rate / 100.0)
        total_tax = cgst_amount + sgst_amount

        self.assertEqual(cgst_rate, 6.0)
        self.assertEqual(sgst_rate, 6.0)
        self.assertEqual(cgst_amount, 60.0)
        self.assertEqual(sgst_amount, 60.0)
        self.assertEqual(total_tax, 120.0)

    def test_regular_medicine_preset_persistence(self):
        # Test storing and reading regular medicine presets
        self.db.set_metadata("regular_medicines_presets", [
            {"medicine_id": "MED001", "name": "Paracetamol 500mg", "qty": 10, "unit_price": 25.0},
            {"medicine_id": "MED002", "name": "Cetirizine 10mg", "qty": 5, "unit_price": 15.0}
        ])
        presets = self.db.get_metadata("regular_medicines_presets")
        self.assertIsNotNone(presets)
        self.assertEqual(len(presets), 2)
        self.assertEqual(presets[0]["name"], "Paracetamol 500mg")

    def test_bonus_scheme_item(self):
        item = SaleItem(
            medicineId="MED001",
            medicineName="Paracetamol 500mg (Bonus Scheme)",
            batchNumber="B-FREE-01",
            batchId="BATCH-001",
            quantity=2,
            unitPrice=0.0,
            mrp=30.0,
            totalAmount=0.0
        )
        self.assertEqual(item.unitPrice, 0.0)
        self.assertEqual(item.totalAmount, 0.0)

if __name__ == "__main__":
    unittest.main()
