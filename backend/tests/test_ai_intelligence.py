# -*- coding: utf-8 -*-
"""
Verification tests for ChatGPT-Grade AI Copilot Intelligence.
Tests drug monographs, salt substitutions, interactions, symptom triage,
safety in pregnancy, dosage queries, and billing.
"""

import unittest
from python_app.core.ai_service import MedicalAIService
from python_app.core.database import JSONDatabase


class TestAICopilotIntelligence(unittest.TestCase):
    def setUp(self):
        self.db = JSONDatabase()
        self.db.load()
        self.ai = MedicalAIService(self.db)

    def test_substitute_query(self):
        res = self.ai.process_query("What are generic substitutes for Augmentin 625?")
        self.assertEqual(res["intent"], "SALT_SUBSTITUTE")
        self.assertIn("Amoxicillin", res["reply_text"])
        self.assertIn("Clavulanic", res["reply_text"])
        self.assertIn("Clavam 625", res["reply_text"])
        # In-stock check: Augmentin is in our local DB
        self.assertIn("In-Stock Substitutes", res["reply_text"])

    def test_alcohol_interaction_query(self):
        res = self.ai.process_query("Can I take Dolo with alcohol?")
        self.assertEqual(res["intent"], "DRUG_INTERACTION")
        self.assertIn("HEPATOTOXIC", res["reply_text"])
        self.assertIn("CYP2E1", res["reply_text"])
        self.assertIn("NAPQI", res["reply_text"])

    def test_clinical_monograph_query(self):
        res = self.ai.process_query("What is Paracetamol?")
        self.assertEqual(res["intent"], "DRUG_MONOGRAPH")
        self.assertIn("Analgesic & Antipyretic", res["reply_text"])
        self.assertIn("4,000 mg", res["reply_text"])

    def test_symptom_triage_query(self):
        res = self.ai.process_query("What should I take for headache?")
        self.assertEqual(res["intent"], "SYMPTOM_TRIAGE")
        self.assertIn("Headache & Migraine", res["reply_text"])
        self.assertIn("Paracetamol 650mg", res["reply_text"])

    def test_pregnancy_safety_query(self):
        res = self.ai.process_query("Can pregnant women take dolo?")
        self.assertEqual(res["intent"], "PREGNANCY_SAFETY")
        self.assertIn("Category B", res["reply_text"])

    def test_dosage_query(self):
        res = self.ai.process_query("How to take Pan D?")
        self.assertEqual(res["intent"], "DOSAGE_GUIDE")
        self.assertIn("before breakfast", res["reply_text"])

    def test_telemetry_sales_query(self):
        res = self.ai.process_query("How much sale today happen?")
        self.assertEqual(res["intent"], "SALES_QA")
        self.assertIn("Sales", res["reply_text"])

    def test_bill_count_query(self):
        res = self.ai.process_query("How much I print today bills?")
        self.assertEqual(res["intent"], "BILLS_COUNT_QA")
        self.assertIn("Bills Generated", res["reply_text"])

    def test_bill_generation_intent(self):
        res = self.ai.process_query("Bill 2 strips of Dolo 650 to Ramesh in Cash")
        self.assertEqual(res["intent"], "BILL_GENERATED")
        self.assertIn("Invoice", res["reply_text"])
        self.assertIn("Ramesh", res["reply_text"])


if __name__ == "__main__":
    unittest.main()
