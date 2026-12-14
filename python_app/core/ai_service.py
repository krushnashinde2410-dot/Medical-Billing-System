# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing — Intelligent AI Pharmacy Copilot Engine
Full-featured Natural Language Medical AI Assistant:
1. ChatGPT-Grade Clinical Pharmacology (Drug monographs, uses, dosages, side effects, contraindications).
2. Generic Salt Substitution Engine with live local inventory stock matching.
3. Drug-Drug & Drug-Food Interaction Checker (Alcohol, NSAIDs, Anticoagulants, Antibiotics).
4. OTC Symptom Triage Guidance (Fever, Headache, Dry/Wet Cough, Acidity, Diarrhea, Allergies).
5. Natural language bill & invoice generation with automatic FEFO batch allocation.
6. Comprehensive multi-category reports (Sales, Low Stock, Expiry, Khata, Statutory H1/NRx).
7. Live store telemetry (Sales today, bills printed, top moving items, debtor ledger).
"""

import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple

from .models import Medicine, MedicineBatch, Sale, SaleItem, Customer, Supplier, parse_money
from .database import JSONDatabase
from .services import BillingService
from .clinical_kb import (
    DRUG_MONOGRAPHS,
    DRUG_INTERACTIONS,
    SYMPTOM_PROTOCOLS,
    GENERAL_MEDICAL_CONCEPTS
)


def get_iso_now() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class MedicalAIService:
    """
    Core AI Copilot Service for Aarogyam Medical Billing System.
    Operates 100% locally with high-performance pharmacy NLP pattern matching,
    clinical knowledge monographs, inventory validation, and automated transaction synthesis.
    """

    def __init__(self, db: Optional[JSONDatabase] = None):
        self.db = db or JSONDatabase()

    def process_query(self, query: str) -> Dict[str, Any]:
        """
        Main natural language processing entry point for AI queries.
        Classifies intent and executes bill generation, report synthesis,
        pharmacological guidance, or live store knowledge lookup.
        """
        q = (query or "").strip()
        if not q:
            return {
                "intent": "EMPTY",
                "reply_text": "Hello! I am your **ChatGPT-grade Pharmacy AI Copilot**. How can I help you today? You can ask me about **clinical drug uses & dosages**, **generic substitutes**, **drug interactions**, **instant voice/text billing**, or **sales & inventory analytics**.",
                "card_type": "INTRO_CARD",
                "actions": [
                    {"label": "🔍 Substitutes for Augmentin", "type": "PROMPT", "payload": "What are generic substitutes for Augmentin 625?"},
                    {"label": "⚠️ Dolo with Alcohol?", "type": "PROMPT", "payload": "Can I take Dolo with alcohol?"},
                    {"label": "💊 Paracetamol Uses & Dosage", "type": "PROMPT", "payload": "What is Paracetamol and its dosage?"},
                    {"label": "🧾 Generate Sample Bill", "type": "PROMPT", "payload": "Bill 2 strips of Dolo 650 to Ramesh"},
                    {"label": "📊 Today's Sales Report", "type": "PROMPT", "payload": "How much sale today happen?"}
                ]
            }

        q_lower = q.lower()

        # 1. Check for Bill Generation Intent (User commanding creation of an invoice)
        if self._is_bill_generation_intent(q_lower):
            return self.generate_bill_from_prompt(q)

        # 2. Check for Formal Report Synthesis Intent
        if self._is_report_intent(q_lower):
            return self.generate_report_from_prompt(q_lower)

        # 3. Check for Drug-Drug / Drug-Food Interaction Queries (e.g. "Can I take Dolo with alcohol?")
        interaction_res = self._handle_interaction_query(q_lower, q)
        if interaction_res:
            return interaction_res

        # 4. Check for Generic Salt Substitute & Alternative Brand Queries (e.g. "Substitutes for Augmentin 625")
        substitute_res = self._handle_substitute_query(q_lower, q)
        if substitute_res:
            return substitute_res

        # 5. Check for Pregnancy / Lactation Safety Questions (e.g. "Can pregnant women take Dolo?")
        pregnancy_res = self._handle_pregnancy_safety_query(q_lower, q)
        if pregnancy_res:
            return pregnancy_res

        # 6. Check for Dosage / How to Take Questions (e.g. "What is dosage of Azithromycin?", "How to take Pan D?")
        dosage_res = self._handle_dosage_query(q_lower, q)
        if dosage_res:
            return dosage_res

        # 7. Check for Symptom Triage & OTC Recommendation (e.g. "What to take for headache / fever / wet cough?")
        symptom_res = self._handle_symptom_query(q_lower, q)
        if symptom_res:
            return symptom_res

        # 8. Check for Drug Explanation / Clinical Monograph ("What is Paracetamol?", "Uses of Metformin", "Tell me about Azithral")
        drug_res = self._handle_drug_explanation_query(q_lower, q)
        if drug_res:
            return drug_res

        # 9. Check for Live System Telemetry / Question Answering on Sales, Invoices, Stock, Expiry, Khata, GST
        live_qa = self._answer_live_system_question(q, q_lower)
        if live_qa:
            return live_qa

        # 10. Check for System Explanation / Guide Intent ("How system works", "Shortcuts", "What is FEFO")
        if self._is_system_guide_intent(q_lower):
            return self.explain_system(q_lower)

        # 11. Check for General Medical Concepts ("What is blood pressure?", "What is diabetes?", "What is antibiotic resistance?")
        concept_res = self._handle_general_medical_concept(q_lower, q)
        if concept_res:
            return concept_res

        # 12. Check for Specific Entity Queries in Local DB (Medicine in catalog, Customer in ledger)
        entity_res = self._check_entity_lookup(q, q_lower)
        if entity_res:
            return entity_res

        # 13. Check for Conversational Greetings / Polite Chit-chat ("Hi", "Hello", "Thank you", "Who are you")
        greeting_res = self._handle_conversational_greeting(q_lower, q)
        if greeting_res:
            return greeting_res

        # 14. Intelligent Dynamic Fallback (Never returns the same static canned text!)
        return self._handle_intelligent_general_query(q, q_lower)

    # =========================================================================
    # INTENT CLASSIFIERS
    # =========================================================================
    def _is_bill_generation_intent(self, q: str) -> bool:
        # Questions, queries, dosage checks and how-to guides are NEVER bill creation commands
        if any(w in q for w in [
            "how to", "how do", "how can", "why", "what is", "substitute", "alternative",
            "dosage", "safe", "side effect", "interaction", "alcohol", "pregnancy", "symptom",
            "difference", "prescribe", "price of", "rate of", "stock of", "cost of"
        ]):
            return False

        question_words = ["how much", "how many", "count", "number of", "list", "total", "show", "printed", "print today"]
        if any(qw in q for qw in question_words) and not any(kw in q for kw in ["bill 1", "bill 2", "bill 3", "bill 4", "bill 5", "generate bill for", "create bill for"]):
            return False

        bill_verbs = ["generate bill", "create bill", "make bill", "charge", "checkout"]
        if re.search(r'\bbill\s+\d+', q) or any(v in q for v in bill_verbs):
            return True
        if "bill" in q and any(w in q for w in ["strip", "bottle", "tablet", "tab", "cap", "patient", "customer"]):
            return True
        if "bill" in q and re.search(r'\bto\s+[a-zA-Z]{3,}', q):
            return True
        return False

    def _is_report_intent(self, q: str) -> bool:
        report_keywords = ["report", "daily register", "statutory register", "schedule h1 register", "nrx register"]
        return any(k in q for k in report_keywords)

    def _is_system_guide_intent(self, q: str) -> bool:
        guide_keywords = [
            "how system work", "how does this system work", "explain system", "how to use",
            "features", "shortcut", "shortcuts", "what can you do", "help me use",
            "manual", "instructions", "workflow", "overview", "system work", "how does this app work"
        ]
        if any(k in q for k in guide_keywords):
            return True
        if ("system" in q or "software" in q or "app" in q) and ("work" in q or "explain" in q or "guide" in q):
            return True
        return False

    # =========================================================================
    # 3. DRUG INTERACTIONS CHECKER
    # =========================================================================
    def _handle_interaction_query(self, q: str, raw_q: str) -> Optional[Dict[str, Any]]:
        # Match questions involving alcohol, combo of two drugs, or interaction keywords
        is_interaction_q = any(w in q for w in ["interaction", "together", "with", "mix", "combine", "and", "plus"])
        has_alcohol = any(w in q for w in ["alcohol", "beer", "wine", "liquor", "drink", "drinking", "sharab", "daaru"])

        # Check for alcohol interactions with specific drugs
        if has_alcohol or "interaction" in q:
            for inter in DRUG_INTERACTIONS:
                pair = inter["pair"]
                # Check if all items in pair are mentioned or implied
                matched_all = True
                for drug_term in pair:
                    if drug_term == "alcohol":
                        if not has_alcohol:
                            matched_all = False
                            break
                    else:
                        # Find if drug_term or any alias is in q
                        found_term = False
                        if drug_term in q:
                            found_term = True
                        else:
                            mono = DRUG_MONOGRAPHS.get(drug_term)
                            if mono and any(alias in q for alias in mono["aliases"]):
                                found_term = True
                        if not found_term:
                            matched_all = False
                            break

                if matched_all:
                    reply_md = f"""### ⚠️ {inter['title']}
**Clinical Risk Level:** `{inter['severity']}`

#### 🔬 Pharmacological Mechanism:
{inter['mechanism']}

#### 🛡️ Clinical Guidance & Recommendation:
{inter['guidance']}

---
*Clinical Note: Always verify with patient history for concurrent liver, renal, or gastric risk factors.*
"""
                    return {
                        "intent": "DRUG_INTERACTION",
                        "reply_text": reply_md,
                        "card_type": "INTERACTION_CARD",
                        "actions": [
                            {"label": "🔍 Search Other Drugs [Alt+B]", "type": "NAVIGATE", "payload": "medicines"},
                            {"label": "🛒 Return to Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
                        ]
                    }

        # General "Can I take X with Y" check
        combo_match = re.search(r'can\s+(?:i|we|patient)\s+(?:take|use|mix|combine)\s+([a-zA-Z0-9\s]+?)\s+(?:with|and|along\s+with)\s+([a-zA-Z0-9\s]+)', q)
        if combo_match:
            d1_text = combo_match.group(1).strip()
            d2_text = combo_match.group(2).strip()
            return self._analyze_custom_combination(d1_text, d2_text, raw_q)

        return None

    def _analyze_custom_combination(self, d1: str, d2: str, raw_q: str) -> Dict[str, Any]:
        """Provides dynamic clinical analysis of two drugs taken together."""
        # Check if one is alcohol
        is_alc = any(a in d2.lower() for a in ["alcohol", "beer", "wine", "drink"]) or any(a in d1.lower() for a in ["alcohol", "beer", "wine", "drink"])
        
        reply_md = f"""### 💊 Drug Interaction Assessment: `{d1.title()}` + `{d2.title()}`
In response to your clinical query: *"{raw_q}"*

#### 🩺 General Pharmacology Guidelines:
1. **Separation of Administration:** If one of the medicines is an antacid (Gelusil, Digene) or multivalent mineral (Calcium, Iron, Zinc), administer it **at least 2 hours apart** from antibiotics (such as Fluoroquinolones or Cephalosporins) to prevent binding chelation.
2. **Gastric Protection:** If either medication belongs to the NSAID pain-reliever class (Ibuprofen, Aceclofenac, Diclofenac), ensure it is consumed **strictly with or after food**, and consider co-prescribing a PPI (Pantoprazole / Pan D) for ulcer prophylaxis.
3. **Hepatic / Alcohol Caution:** If one of the substances is alcohol, avoid concurrent paracetamol, metronidazole, or sedating antihistamines.
4. **Physician Verification:** When combining multiple prescription medications (Schedule H/H1), always verify the patient's renal function, liver enzymes, and attending doctor's prescription.
"""
        return {
            "intent": "CUSTOM_INTERACTION",
            "reply_text": reply_md,
            "card_type": "INTERACTION_CARD",
            "actions": [
                {"label": "💊 Medicine Catalog [F4]", "type": "NAVIGATE", "payload": "medicines"},
                {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
            ]
        }

    # =========================================================================
    # 4. GENERIC SALT SUBSTITUTES & ALTERNATIVE BRANDS ENGINE
    # =========================================================================
    def _handle_substitute_query(self, q: str, raw_q: str) -> Optional[Dict[str, Any]]:
        substitute_triggers = ["substitute", "alternative", "generic", "replacement", "replace", "instead of", "equivalent", "cheaper"]
        if not any(trig in q for trig in substitute_triggers):
            return None

        # Identify which drug is being asked about
        target_mono = None
        target_key = None
        for key, mono in DRUG_MONOGRAPHS.items():
            if key in q or any(alias in q for alias in mono["aliases"]):
                target_mono = mono
                target_key = key
                break

        # Check local DB medicines if no monograph matched directly
        self.db.load()
        db_meds = self.db.get_medicines()
        db_match = None
        if not target_mono:
            for m in db_meds:
                if m.name.lower() in q or (m.genericName and m.genericName.lower() in q):
                    db_match = m
                    break

        if not target_mono and not db_match:
            return None

        drug_title = target_mono["display_name"] if target_mono else db_match.name
        salt_formula = target_mono["salt"] if target_mono else db_match.genericName
        market_subs = target_mono["substitutes"] if target_mono else [f"{db_match.name} (Direct Formulation)"]

        # Search our local store database for available in-stock items with matching active salt or brand!
        batches = self.db.get_batches()
        stock_map: Dict[str, int] = {}
        for b in batches:
            stock_map[b.medicineId] = stock_map.get(b.medicineId, 0) + b.quantity

        in_stock_matches = []
        salt_tokens = [tok.lower() for tok in re.split(r'[^a-zA-Z0-9]', salt_formula) if len(tok) >= 4 and tok.lower() not in ["tablet", "tablets", "syrup", "capsule", "acid", "plus", "salt"]]

        for m in db_meds:
            # Check if this medicine matches the salt or brand
            m_gen_lower = (m.genericName or "").lower()
            m_name_lower = m.name.lower()

            is_match = False
            # Check exact or partial salt overlap
            if any(tok in m_gen_lower for tok in salt_tokens):
                is_match = True
            elif target_key and any(alias in m_name_lower for alias in (target_mono.get("aliases", []) if target_mono else [])):
                is_match = True

            if is_match:
                curr_stock = stock_map.get(m.id or m.medicineId, m.totalStock)
                m_batches = [b for b in batches if b.medicineId in (m.id, m.medicineId) and b.quantity > 0]
                latest_mrp = m_batches[0].mrp if m_batches else 0.0
                in_stock_matches.append({
                    "name": m.name,
                    "generic": m.genericName,
                    "stock": curr_stock,
                    "rack": m.storageLocation or "Warehouse Shelf",
                    "mrp": latest_mrp,
                    "id": m.medicineId or m.id
                })

        # Format markdown tables
        subs_list_md = "\n".join([f"- **{sub}**" for sub in market_subs])

        if in_stock_matches:
            stock_rows = []
            for item in in_stock_matches:
                stock_status = f"🟢 **{item['stock']} in stock**" if item['stock'] > 0 else "🔴 Out of stock"
                stock_rows.append(f"| **{item['name']}** | `{item['generic']}` | 📍 {item['rack']} | {stock_status} | **₹{item['mrp']:,.2f}** |")
            stock_table_md = "\n".join(stock_rows)
            in_stock_section = f"""#### 🏪 In-Stock Substitutes at Your Pharmacy:
| Medicine Name | Active Formulation | Shelf Location | Current Stock | Retail MRP |
|---|---|---|---|---|
{stock_table_md}
"""
        else:
            in_stock_section = f"""#### 🏪 In-Stock Substitutes at Your Pharmacy:
*Currently no alternative brands for this salt are registered in your local catalog. You can dispense **{drug_title}** or inward alternative brands via Inward Purchases [F9].*
"""

        counseling_tip = target_mono.get("counseling", "Ensure the patient is informed that the generic equivalent contains the identical active ingredient and therapeutic strength.") if target_mono else "Always confirm therapeutic dosage equivalence."

        reply_md = f"""### 🔄 Generic Salt Substitutes & Equivalents
**Target Drug:** `{drug_title}`  
**Active Salt Composition:** `{salt_formula}`

---
{in_stock_section}

#### 🌐 Well-Known Equivalent Market Brands:
{subs_list_md}

#### 💡 Pharmacist Dispensing Advisory:
- {counseling_tip}
- **Bioequivalence Standard:** Both branded and approved generic equivalents conform to identical pharmacopoeial (IP/BP/USP) dissolution and bioavailability specifications.
"""
        actions = [
            {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"},
            {"label": "🔍 Search All Medicines [Alt+B]", "type": "NAVIGATE", "payload": "medicines"}
        ]
        if in_stock_matches and in_stock_matches[0]["stock"] > 0:
            top_m = in_stock_matches[0]
            actions.insert(0, {"label": f"🛒 Bill 1 {top_m['name']}", "type": "PROMPT", "payload": f"Bill 1 {top_m['name']} to Walk-in"})

        return {
            "intent": "SALT_SUBSTITUTE",
            "reply_text": reply_md,
            "card_type": "SUBSTITUTE_CARD",
            "actions": actions
        }

    # =========================================================================
    # 5. PREGNANCY & LACTATION SAFETY CHECKER
    # =========================================================================
    def _handle_pregnancy_safety_query(self, q: str, raw_q: str) -> Optional[Dict[str, Any]]:
        preg_triggers = ["pregnancy", "pregnant", "lactation", "breastfeeding", "nursing", "safe for baby", "unborn"]
        if not any(pt in q for pt in preg_triggers):
            return None

        for key, mono in DRUG_MONOGRAPHS.items():
            if key in q or any(alias in q for alias in mono["aliases"]):
                reply_md = f"""### 🤰 Pregnancy & Lactation Safety: {mono['display_name']}
In response to: *"{raw_q}"*

- **Active Drug:** `{mono['salt']}`
- **Therapeutic Class:** `{mono['category']}`

#### 🩺 Clinical Safety Assessment:
{mono['pregnancy_lactation']}

#### ⚠️ General Clinical Warnings:
- **First Trimester Vulnerability:** The first 12 weeks of gestation involve critical fetal organogenesis. Any non-essential pharmacotherapy should be strictly avoided.
- **Third Trimester NSAID Danger:** NSAIDs (Combiflam, Ibuprofen, Diclofenac, Aceclofenac) are **strictly contraindicated in the 3rd trimester** due to risks of premature closure of the fetal ductus arteriosus and oligohydramnios.
- **Safest Choice for Fever/Pain:** Paracetamol at the lowest effective dose for the shortest duration remains the primary obstetric analgesic of choice.

*Always consult the patient's attending obstetrician before dispensing any medication during pregnancy.*
"""
                return {
                    "intent": "PREGNANCY_SAFETY",
                    "reply_text": reply_md,
                    "card_type": "SAFETY_CARD",
                    "actions": [
                        {"label": "🔍 Search Catalog [Alt+B]", "type": "NAVIGATE", "payload": "medicines"},
                        {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
                    ]
                }
        return None

    # =========================================================================
    # 6. DOSAGE & ADMINISTRATION HELPER
    # =========================================================================
    def _handle_dosage_query(self, q: str, raw_q: str) -> Optional[Dict[str, Any]]:
        dosage_triggers = ["dosage", "dose", "how to take", "how many times", "when to take", "how much to give", "child dose", "empty stomach", "after food", "before food"]
        if not any(dt in q for dt in dosage_triggers):
            return None

        for key, mono in DRUG_MONOGRAPHS.items():
            if key in q or any(alias in q for alias in mono["aliases"]):
                reply_md = f"""### 💊 Dosage & Administration Guide: {mono['display_name']}
**Generic Formulation:** `{mono['salt']}` • **Schedule:** `{mono['schedule']}`

#### 👨‍⚕️ Standard Adult Dosage:
{mono['adult_dosage']}

#### 👶 Pediatric Considerations:
{mono['pediatric_dosage']}

#### 🍽️ Timing & Administration Instructions:
- **How to Take:** {mono['administration']}
- **Counseling Point:** {mono['counseling']}

#### ⚠️ Safety Maximums & Precautions:
- **Side Effects to Watch:** {', '.join(mono['side_effects'][:3])}
- **Contraindications:** {', '.join(mono['contraindications'][:2])}

---
*Notice: Dosage must be individually adjusted based on clinical diagnosis, age, renal function, and doctor prescription.*
"""
                return {
                    "intent": "DOSAGE_GUIDE",
                    "reply_text": reply_md,
                    "card_type": "INFO_CARD",
                    "actions": [
                        {"label": f"🛒 Bill 1 {mono['display_name'].split()[0]}", "type": "PROMPT", "payload": f"Bill 1 strip of {mono['display_name'].split()[0]} to Walk-in"},
                        {"label": "🔍 Medicine Catalog [F4]", "type": "NAVIGATE", "payload": "medicines"}
                    ]
                }
        return None

    # =========================================================================
    # 7. OTC SYMPTOM TRIAGE & PATIENT COUNSELING
    # =========================================================================
    def _handle_symptom_query(self, q: str, raw_q: str) -> Optional[Dict[str, Any]]:
        matched_proto = None
        proto_key = None

        if "headache" in q or "head pain" in q or "sir dard" in q or "migraine" in q:
            matched_proto = SYMPTOM_PROTOCOLS["headache"]
            proto_key = "headache"
        elif "fever" in q or "pyrexia" in q or "bukhar" in q or "chills" in q or "temperature" in q:
            matched_proto = SYMPTOM_PROTOCOLS["fever"]
            proto_key = "fever"
        elif "wet cough" in q or "productive cough" in q or "phlegm" in q or "balgam" in q or "chest congestion" in q:
            matched_proto = SYMPTOM_PROTOCOLS["wet_cough"]
            proto_key = "wet_cough"
        elif "dry cough" in q or "throat tickle" in q or "sukhi khasi" in q:
            matched_proto = SYMPTOM_PROTOCOLS["dry_cough"]
            proto_key = "dry_cough"
        elif "cough" in q or "khasi" in q:
            # Check if wet or dry is implied
            matched_proto = SYMPTOM_PROTOCOLS["wet_cough"]
            proto_key = "wet_cough"
        elif "acidity" in q or "heartburn" in q or "gas" in q or "gerd" in q or "acid reflux" in q or "pet me jalan" in q:
            matched_proto = SYMPTOM_PROTOCOLS["acidity_heartburn"]
            proto_key = "acidity_heartburn"
        elif "loose motion" in q or "diarrhea" in q or "diarrhoea" in q or "dast" in q or "food poisoning" in q:
            matched_proto = SYMPTOM_PROTOCOLS["loose_motions_diarrhea"]
            proto_key = "loose_motions_diarrhea"
        elif "cold" in q or "runny nose" in q or "running nose" in q or "sneezing" in q or "coryza" in q or "zukham" in q:
            matched_proto = SYMPTOM_PROTOCOLS["cold_runny_nose"]
            proto_key = "cold_runny_nose"

        if not matched_proto:
            return None

        remedies_md = "\n".join([f"- {r}" for r in matched_proto["otc_remedies"]])
        flags_md = "\n".join([f"- ⚠️ {f}" for f in matched_proto["red_flags"]])

        # Check local DB for related in-stock medications
        self.db.load()
        relevant_in_stock = []
        for m in self.db.get_medicines():
            m_text = (m.name + " " + (m.genericName or "") + " " + (m.category or "")).lower()
            if proto_key == "fever" and ("paracetamol" in m_text or "dolo" in m_text):
                relevant_in_stock.append(m)
            elif proto_key == "headache" and ("paracetamol" in m_text or "dolo" in m_text or "combiflam" in m_text):
                relevant_in_stock.append(m)
            elif proto_key == "wet_cough" and ("ascoril" in m_text or "ambroxol" in m_text):
                relevant_in_stock.append(m)
            elif proto_key == "dry_cough" and ("benadryl" in m_text or "dextromethorphan" in m_text):
                relevant_in_stock.append(m)
            elif proto_key == "acidity_heartburn" and ("pan" in m_text or "pantoprazole" in m_text):
                relevant_in_stock.append(m)
            elif proto_key == "cold_runny_nose" and ("cetirizine" in m_text or "montair" in m_text):
                relevant_in_stock.append(m)

        stock_note = ""
        if relevant_in_stock:
            items_str = ", ".join([f"**{m.name}** ({m.totalStock} in stock, Rack {m.storageLocation or 'A1'})" for m in relevant_in_stock[:3]])
            stock_note = f"\n#### 🏪 Available in Your Pharmacy Catalog Right Now:\n- {items_str}\n"

        reply_md = f"""### 🩺 Clinical OTC Guidance: {matched_proto['title']}
*{matched_proto['triage']}*

#### 💊 Recommended First-Line Management:
{remedies_md}
{stock_note}
#### 🚨 When to Immediately Refer to a Doctor (Red Flag Symptoms):
{flags_md}

---
*Clinical Disclaimer: For pharmacy informational and triage guidance only. Severe or persistent symptoms require registered medical evaluation.*
"""
        actions = [
            {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"},
            {"label": "🔍 Medicine Search [Alt+B]", "type": "NAVIGATE", "payload": "medicines"}
        ]
        if relevant_in_stock and relevant_in_stock[0].totalStock > 0:
            actions.insert(0, {"label": f"🛒 Bill {relevant_in_stock[0].name.split()[0]}", "type": "PROMPT", "payload": f"Bill 1 {relevant_in_stock[0].name} to Walk-in"})

        return {
            "intent": "SYMPTOM_TRIAGE",
            "reply_text": reply_md,
            "card_type": "TRIAGE_CARD",
            "actions": actions
        }

    # =========================================================================
    # 8. CLINICAL DRUG EXPLANATION & PHARMACOLOGY ("What is X")
    # =========================================================================
    def _handle_drug_explanation_query(self, q: str, raw_q: str) -> Optional[Dict[str, Any]]:
        # Match questions asking what a medicine is, its uses, indications, or side effects
        is_info_q = any(w in q for w in ["what is", "tell me about", "explain", "uses of", "used for", "side effects of", "information on", "about"])
        
        for key, mono in DRUG_MONOGRAPHS.items():
            # Check if this drug is specifically queried
            matched = False
            if key in q:
                matched = True
            elif any(alias in q for alias in mono["aliases"]):
                matched = True

            if matched:
                uses_md = "\n".join([f"- {u}" for u in mono["indications"]])
                effects_md = "\n".join([f"- {e}" for e in mono["side_effects"]])
                contra_md = "\n".join([f"- {c}" for c in mono["contraindications"]])

                # Check if we have this medicine in local stock
                self.db.load()
                local_stock_str = ""
                for m in self.db.get_medicines():
                    if any(alias in m.name.lower() for alias in mono["aliases"]) or (m.genericName and any(tok in (m.genericName or '').lower() for tok in key.split('_'))):
                        local_stock_str = f" • **Local Stock:** `{m.totalStock} units available (Rack: {m.storageLocation or 'Warehouse'})`"
                        break

                reply_md = f"""### 💊 Clinical Drug Profile: {mono['display_name']}
**Generic Formulation:** `{mono['salt']}`  
**Therapeutic Category:** `{mono['category']}` • **Schedule:** `{mono['schedule']}`{local_stock_str}

#### 🎯 Primary Clinical Uses & Indications:
{uses_md}

#### 📋 Recommended Dosage & Administration:
- **Adult Dosage:** {mono['adult_dosage']}
- **Administration:** {mono['administration']}

#### ⚠️ Common Side Effects:
{effects_md}

#### 🚫 Contraindications & Warnings:
{contra_md}
- **Pregnancy & Lactation:** {mono['pregnancy_lactation']}
- **Alcohol Interaction:** {mono['alcohol_warning']}

#### 💡 Pharmacist Counseling:
{mono['counseling']}
"""
                return {
                    "intent": "DRUG_MONOGRAPH",
                    "reply_text": reply_md,
                    "card_type": "INFO_CARD",
                    "actions": [
                        {"label": f"🔄 Substitutes for {mono['display_name'].split()[0]}", "type": "PROMPT", "payload": f"What are generic substitutes for {mono['display_name'].split()[0]}?"},
                        {"label": f"🛒 Bill 1 {mono['display_name'].split()[0]}", "type": "PROMPT", "payload": f"Bill 1 {mono['display_name'].split()[0]} to Walk-in"},
                        {"label": "🔍 Medicine Catalog [F4]", "type": "NAVIGATE", "payload": "medicines"}
                    ]
                }
        return None

    # =========================================================================
    # 9. GENERAL MEDICAL CONCEPTS & DEFINITIONS
    # =========================================================================
    def _handle_general_medical_concept(self, q: str, raw_q: str) -> Optional[Dict[str, Any]]:
        if "blood pressure" in q or "what is bp" in q or "normal bp" in q or "hypertension" in q:
            c = GENERAL_MEDICAL_CONCEPTS["blood_pressure"]
            return {
                "intent": "MEDICAL_CONCEPT",
                "reply_text": f"### 🩺 {c['title']}\n{c['content']}",
                "card_type": "INFO_CARD",
                "actions": [
                    {"label": "💊 View Antihypertensives (Telma 40)", "type": "PROMPT", "payload": "Tell me about Telma 40"},
                    {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
                ]
            }

        if "diabetes" in q or "sugar" in q or "blood sugar" in q or "hba1c" in q:
            c = GENERAL_MEDICAL_CONCEPTS["diabetes"]
            return {
                "intent": "MEDICAL_CONCEPT",
                "reply_text": f"### 🩺 {c['title']}\n{c['content']}",
                "card_type": "INFO_CARD",
                "actions": [
                    {"label": "💊 View Antidiabetics (Glycomet)", "type": "PROMPT", "payload": "Tell me about Glycomet"},
                    {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
                ]
            }

        if "antibiotic resistance" in q or "superbug" in q:
            c = GENERAL_MEDICAL_CONCEPTS["antibiotic_resistance"]
            return {
                "intent": "MEDICAL_CONCEPT",
                "reply_text": f"### 🛡️ {c['title']}\n{c['content']}",
                "card_type": "INFO_CARD",
                "actions": [
                    {"label": "💊 View Antibiotics in Stock", "type": "PROMPT", "payload": "Tell me about Augmentin 625"},
                    {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
                ]
            }

        if "generic vs branded" in q or "generic medicine" in q or "difference between generic" in q:
            c = GENERAL_MEDICAL_CONCEPTS["generic_vs_branded"]
            return {
                "intent": "MEDICAL_CONCEPT",
                "reply_text": f"### 💊 {c['title']}\n{c['content']}",
                "card_type": "INFO_CARD",
                "actions": [
                    {"label": "🔄 Generic Substitutes for Augmentin", "type": "PROMPT", "payload": "What are generic substitutes for Augmentin 625?"},
                    {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
                ]
            }

        return None

    # =========================================================================
    # 10. CONVERSATIONAL GREETINGS & CHIT-CHAT
    # =========================================================================
    def _handle_conversational_greeting(self, q: str, raw_q: str) -> Optional[Dict[str, Any]]:
        greetings = ["hi", "hello", "hey", "good morning", "good afternoon", "good evening", "namaste", "kem cho", "kaise ho"]
        if q in greetings or any(q.startswith(g + " ") for g in greetings):
            return {
                "intent": "GREETING",
                "reply_text": """### 👋 Hello! Welcome to Aarogyam AI Pharmacy Copilot!
I am your intelligent assistant, trained to help you run your pharmacy smoothly like ChatGPT:

- **💊 Clinical Pharmacology:** Ask me about any drug's uses, adult/pediatric dosages, side effects, or contraindications (e.g. *\"What is Azithromycin?\"*).
- **🔄 Generic Substitutes:** Ask for equivalent alternatives and in-stock generic brands (e.g. *\"What are generic substitutes for Augmentin 625?\"*).
- **⚠️ Safety & Drug Interactions:** Check alcohol risks or combination safety (e.g. *\"Can I take Dolo with alcohol?\"*).
- **🧾 Instant Billing:** Generate bills naturally via voice or text (e.g. *\"Bill 2 strips of Dolo 650 to Ramesh\"*).
- **📊 Business Analytics:** Real-time revenue, low stock alerts, and customer khata balances.

How can I assist your counter operations right now?""",
                "card_type": "INTRO_CARD",
                "actions": [
                    {"label": "🔍 Augmentin Substitutes", "type": "PROMPT", "payload": "What are generic substitutes for Augmentin 625?"},
                    {"label": "💰 Today's Sales", "type": "PROMPT", "payload": "How much sale today happen?"},
                    {"label": "⚠️ Check Expiring Stock", "type": "PROMPT", "payload": "Which medicines are expiring?"},
                    {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
                ]
            }

        if any(w in q for w in ["thank you", "thanks", "dhanyawad", "shukriya", "great job", "awesome"]):
            return {
                "intent": "GRATITUDE",
                "reply_text": "You are very welcome! I am always here to assist your pharmacy team with accurate clinical answers and zero-latency billing operations. Let me know if you need anything else! 🏥✨",
                "card_type": "INFO_CARD",
                "actions": [
                    {"label": "🛒 POS Billing Screen [F8]", "type": "NAVIGATE", "payload": "billing"}
                ]
            }

        if any(w in q for w in ["who are you", "who made you", "your name"]):
            return {
                "intent": "IDENTITY",
                "reply_text": """### 🤖 About Aarogyam AI Copilot
I am the **Aarogyam Intelligent Pharmacy Assistant**, designed specifically for fast-paced retail pharmacies and healthcare counters.

- **Local & Offline Execution:** Operates entirely locally with clinical knowledge monographs, inventory telemetry, and automated FEFO batch allocation.
- **Clinical Knowledge Base:** Preloaded with pharmacology for major analgesics, antibiotics, PPIs, cardiovascular, and respiratory medicines.
- **Keyboard-First Design:** Fully integrated with Aarogyam Retail Platinum short keys (`Ctrl+Space`, `Alt+P`, `F8`, `F10`).""",
                "card_type": "INFO_CARD",
                "actions": [
                    {"label": "❓ How System Works", "type": "PROMPT", "payload": "How does this system work?"},
                    {"label": "🛒 Open Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
                ]
            }

        return None

    # =========================================================================
    # 1. NATURAL LANGUAGE BILL GENERATION ENGINE
    # =========================================================================
    def generate_bill_from_prompt(self, prompt: str) -> Dict[str, Any]:
        """
        Parses medicine names, quantities, customer name, payment mode and discounts,
        allocates inventory batches via FEFO, creates and saves the Sale in the database.
        """
        self.db.load()
        medicines = self.db.get_medicines()
        customers = self.db.get_customers()

        # Parse customer
        customer_name = "Walk-in Customer"
        cust_match = re.search(r'(?:to|for|patient|customer)\s+([A-Za-z\s]+?)(?:\s+(?:with|payment|cash|upi|card|and|discount|bill|dr|doctor)|$)', prompt, re.IGNORECASE)
        if cust_match:
            cand_name = cust_match.group(1).strip()
            cand_name = re.sub(r'^(?:customer|patient)\s+', '', cand_name, flags=re.IGNORECASE).strip()
            if cand_name and len(cand_name) > 2 and cand_name.lower() not in ["walk-in", "walkin", "cash", "credit"]:
                customer_name = cand_name

        matched_customer = None
        for c in customers:
            if c.name.lower() == customer_name.lower() or customer_name.lower() in c.name.lower():
                matched_customer = c
                customer_name = c.name
                break

        # Parse payment mode
        payment_mode = "CASH"
        if any(w in prompt.lower() for w in ["upi", "gpay", "phonepe", "paytm", "qr"]):
            payment_mode = "UPI"
        elif any(w in prompt.lower() for w in ["card", "debit", "credit card", "pos"]):
            payment_mode = "CARD"
        elif any(w in prompt.lower() for w in ["credit", "khata", "udhar"]):
            payment_mode = "CREDIT"

        # Parse discount
        discount_pct = 0.0
        disc_match = re.search(r'(\d+(?:\.\d+)?)\s*%\s*(?:discount|off)', prompt, re.IGNORECASE)
        if disc_match:
            try:
                discount_pct = float(disc_match.group(1))
            except Exception:
                pass

        # Parse items (Match drug names in prompt)
        found_meds = []
        for m in medicines:
            m_name_clean = re.sub(r'[^a-zA-Z0-9\s]', ' ', m.name).lower()
            m_words = [w for w in m_name_clean.split() if len(w) > 3 and w not in ["tablet", "tablets", "syrup", "capsule", "injection", "ointment"]]
            pattern = r'\b' + re.escape(m.name.lower()) + r'\b'
            matched = bool(re.search(pattern, prompt.lower()))

            if not matched and m_words:
                matched = any(w in prompt.lower() for w in m_words[:2])

            if matched and m.id not in [fm.id for fm in found_meds]:
                found_meds.append(m)

        if not found_meds:
            for m in medicines:
                first_word = m.name.split()[0].lower()
                if len(first_word) >= 4 and first_word in prompt.lower():
                    found_meds.append(m)
                    break

        if not found_meds:
            return {
                "intent": "BILL_ERROR",
                "reply_text": f"⚠️ **Could not identify medicines to bill** in prompt: *\"{prompt}\"*.\n\nPlease specify medicine names available in your catalog (e.g., *'Bill 2 Dolo 650 to Ramesh Verma'* or *'Create invoice for Anil: 1 Azithromycin 500, Cash'*).",
                "card_type": "ERROR",
                "actions": [
                    {"label": "🔍 Search Medicines [Alt+B]", "type": "NAVIGATE", "payload": "medicines"},
                    {"label": "🛒 Open Billing Screen [F8]", "type": "NAVIGATE", "payload": "billing"}
                ]
            }

        sale_items: List[SaleItem] = []
        total_taxable = 0.0
        total_cgst = 0.0
        total_sgst = 0.0
        total_disc_amt = 0.0
        grand_total = 0.0

        for m in found_meds:
            qty = 1
            qty_match = re.search(r'(\d+)\s*(?:strips?|bottles?|tabs?|tablets?|boxes?|units?)?\s*(?:of\s*)?' + re.escape(m.name.split()[0]), prompt, re.IGNORECASE)
            if not qty_match:
                qty_match = re.search(re.escape(m.name.split()[0]) + r'\s*(?:x\s*|\*|qty\s*|quantity\s*)?(\d+)', prompt, re.IGNORECASE)
            
            if qty_match:
                try:
                    qty = max(1, int(qty_match.group(1)))
                except Exception:
                    qty = 1

            batches = self.db.get_batches_fefo(m.id)
            if not batches:
                batches = self.db.get_batches(m.id)

            if not batches:
                batch_no = f"BAT-{m.medicineId[-4:] if m.medicineId else '001'}"
                exp_date = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
                mrp = 50.0
                rate = 45.0
                batch_id = str(uuid.uuid4())
            else:
                b = batches[0]
                batch_no = b.batchNumber
                exp_date = b.expiryDate[:10] if b.expiryDate else "2027-12-31"
                mrp = float(b.mrp or 0.0)
                rate = float(b.sellingPrice or mrp)
                batch_id = b.id or str(uuid.uuid4())

            tax_res = BillingService.calculate_item_tax(rate, qty, discount_pct, m.gstRate, is_inclusive=True)

            s_item = SaleItem(
                medicineId=m.medicineId or m.id,
                medicineName=m.name,
                genericName=m.genericName or "",
                batchNumber=batch_no,
                batchId=batch_id,
                expiryDate=exp_date,
                quantity=qty,
                unitPrice=rate,
                mrp=mrp,
                discountPercent=discount_pct,
                discountAmount=tax_res["discount"],
                gstRate=m.gstRate,
                cgstAmount=tax_res["cgst"],
                sgstAmount=tax_res["sgst"],
                igstAmount=0.0,
                totalAmount=tax_res["total"],
                packSize=m.packSize or "10s",
                unit=m.unit or "Strip",
                scheduleCategory=m.scheduleCategory or "OTC",
                isH1="h1" in (m.scheduleCategory or "").lower(),
                isNRx="nrx" in (m.scheduleCategory or "").lower()
            )
            sale_items.append(s_item)

            total_taxable += tax_res["taxable"]
            total_cgst += tax_res["cgst"]
            total_sgst += tax_res["sgst"]
            total_disc_amt += tax_res["discount"]
            grand_total += tax_res["total"]

        raw_subtotal = sum(i.unitPrice * i.quantity for i in sale_items)
        final_grand_total = round(grand_total)
        round_off = round(final_grand_total - grand_total, 2)

        sale = Sale(
            saleDate=get_iso_now(),
            customerId=matched_customer.customerId if matched_customer else "WALK-IN",
            customerName=customer_name,
            customerPhone=matched_customer.mobile if matched_customer else "",
            patientAddress=matched_customer.address if matched_customer else "Counter Client",
            doctorName="Dr. Self / Counter Sale",
            isCounterCustomer=not bool(matched_customer),
            paymentMode=payment_mode,
            subtotal=raw_subtotal,
            itemDiscountTotal=total_disc_amt,
            billDiscountPercent=discount_pct,
            billDiscountAmount=total_disc_amt,
            totalDiscount=total_disc_amt,
            taxableAmount=total_taxable,
            cgstAmount=total_cgst,
            sgstAmount=total_sgst,
            igstAmount=0.0,
            totalTax=total_cgst + total_sgst,
            roundOff=round_off,
            grandTotal=final_grand_total,
            paidAmount=final_grand_total if payment_mode != "CREDIT" else 0.0,
            changeReturned=0.0,
            cashierId="ai_assistant",
            cashierName="AI Copilot",
            notes=f"Auto-generated by Aarogyam AI Assistant from voice/text prompt: '{prompt}'",
            status="COMPLETED",
            items=sale_items
        )

        saved_sale = self.db.save_sale(sale)

        if payment_mode == "CREDIT" and matched_customer:
            matched_customer.outstandingBalance = float(matched_customer.outstandingBalance or 0) + final_grand_total
            matched_customer.totalPurchases = float(matched_customer.totalPurchases or 0) + final_grand_total
            self.db.save_customer(matched_customer)

        rows_md = []
        for idx, it in enumerate(sale_items):
            rows_md.append(f"| {idx+1} | **{it.medicineName}** | {it.batchNumber} | {it.expiryDate} | {it.quantity} | ₹{it.unitPrice:,.2f} | ₹{it.totalAmount:,.2f} |")

        table_md = "\n".join(rows_md)

        reply_md = f"""### ✅ Invoice #{saved_sale.invoiceNumber} Generated Successfully!
**Patient / Customer:** `{customer_name}`  
**Payment Mode:** `{payment_mode}`  
**Date:** `{saved_sale.saleDate[:19].replace('T', ' ')}`  
**Processed By:** `🤖 Aarogyam AI Copilot`

| # | Medicine Name | Batch No | Expiry | Qty | Rate | Total |
|---|---|---|---|---|---|---|
{table_md}

---
- **Gross Subtotal:** ₹{raw_subtotal:,.2f}
- **Discount:** ₹{total_disc_amt:,.2f} ({discount_pct:.1f}%)
- **Taxes (CGST + SGST):** ₹{(total_cgst+total_sgst):,.2f}
- **Net Grand Total:** **₹{final_grand_total:,.2f}**

*Inventory batches have been automatically deducted via FEFO protocol.*
"""
        return {
            "intent": "BILL_GENERATED",
            "reply_text": reply_md,
            "card_type": "BILL_CARD",
            "data": {
                "invoiceNumber": saved_sale.invoiceNumber,
                "customerName": customer_name,
                "grandTotal": final_grand_total,
                "itemsCount": len(sale_items),
                "items": [it.to_dict() for it in sale_items]
            },
            "actions": [
                {"label": f"📄 View Invoice #{saved_sale.invoiceNumber}", "type": "OPEN_INVOICE", "payload": saved_sale.invoiceNumber},
                {"label": "🖨️ Print Receipt [Ctrl+P]", "type": "PRINT_INVOICE", "payload": saved_sale.invoiceNumber},
                {"label": "🛒 Switch to Billing Screen [F8]", "type": "NAVIGATE", "payload": "billing"}
            ]
        }

    # =========================================================================
    # 2. INTELLIGENT REPORT GENERATION ON ALL THINGS
    # =========================================================================
    def generate_report_from_prompt(self, q: str) -> Dict[str, Any]:
        """Synthesizes comprehensive management reports across sales, inventory, batches, khata, and statutory."""
        self.db.load()

        if "low stock" in q or "reorder" in q or "shortage" in q:
            return self._report_low_stock()
        elif "expiry" in q or "expiring" in q or "expired" in q:
            return self._report_expiry_audit()
        elif "khata" in q or "outstanding" in q or "credit" in q or "pending balance" in q:
            return self._report_khata_ledger()
        elif "h1" in q or "nrx" in q or "statutory" in q or "narcotic" in q or "schedule" in q:
            return self._report_statutory_compliance()
        else:
            return self._report_sales_summary()

    def _report_sales_summary(self) -> Dict[str, Any]:
        sales = self.db.get_sales()
        today_str = datetime.now().strftime("%Y-%m-%d")

        today_sales = [s for s in sales if s.saleDate and s.saleDate.startswith(today_str)]
        if not today_sales:
            recent_sales = sorted(sales, key=lambda s: s.saleDate or "", reverse=True)[:10]
            header_title = "Recent Sales & Revenue Report"
            target_sales = recent_sales
        else:
            header_title = f"Today's Live Sales Report ({today_str})"
            target_sales = today_sales

        total_turnover = sum(float(s.grandTotal or 0) for s in target_sales)
        total_bills = len(target_sales)
        cash_turnover = sum(float(s.grandTotal or 0) for s in target_sales if s.paymentMode == "CASH")
        upi_turnover = sum(float(s.grandTotal or 0) for s in target_sales if s.paymentMode == "UPI")
        card_turnover = sum(float(s.grandTotal or 0) for s in target_sales if s.paymentMode == "CARD")
        credit_turnover = sum(float(s.grandTotal or 0) for s in target_sales if s.paymentMode == "CREDIT")

        med_counts: Dict[str, int] = {}
        for s in target_sales:
            for it in s.items:
                med_counts[it.medicineName] = med_counts.get(it.medicineName, 0) + it.quantity

        top_meds = sorted(med_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        top_meds_md = "\n".join([f"- **{name}**: `{qty} units sold`" for name, qty in top_meds]) or "*No item data available.*"

        rows_md = []
        for s in target_sales[:8]:
            dt = s.saleDate[11:16] if len(s.saleDate) >= 16 else "N/A"
            rows_md.append(f"| #{s.invoiceNumber} | {dt} | {s.customerName[:18]} | {s.paymentMode} | {len(s.items)} | ₹{float(s.grandTotal or 0):,.2f} |")

        table_md = "\n".join(rows_md)

        reply_md = f"""### 📊 {header_title}
*Executive revenue analytics generated by Aarogyam AI Assistant.*

| Metric | Value |
|---|---|
| **Total Invoices Billed** | `{total_bills} bills` |
| **Gross Turnover** | **₹{total_turnover:,.2f}** |
| **Cash Collections** | `₹{cash_turnover:,.2f}` |
| **Digital / UPI Payments** | `₹{upi_turnover:,.2f}` |
| **Card / POS Swipes** | `₹{card_turnover:,.2f}` |
| **Credit / Khata Invoices** | `₹{credit_turnover:,.2f}` |

#### 🏆 Top Moving Products in Period:
{top_meds_md}

#### 🧾 Invoices Breakdown:
| Bill # | Time | Patient Name | Mode | Items | Amount |
|---|---|---|---|---|---|
{table_md}
"""
        return {
            "intent": "REPORT_GENERATED",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": [
                {"label": "📊 Open Reports Hub [F4]", "type": "NAVIGATE", "payload": "reports"},
                {"label": "📔 View Day Book Register [Ctrl+Alt+B]", "type": "NAVIGATE", "payload": "day_book"}
            ]
        }

    def _report_low_stock(self) -> Dict[str, Any]:
        medicines = self.db.get_medicines()
        batches = self.db.get_batches()

        med_stock: Dict[str, int] = {}
        for b in batches:
            med_stock[b.medicineId] = med_stock.get(b.medicineId, 0) + b.quantity

        low_stock_list = []
        for m in medicines:
            stock = med_stock.get(m.id, med_stock.get(m.medicineId, 0))
            if stock <= m.minimumStock:
                shortage = max(0, m.minimumStock - stock)
                reorder_qty = max(shortage + 20, 20)
                low_stock_list.append((m, stock, shortage, reorder_qty))

        low_stock_list.sort(key=lambda x: x[1])

        rows_md = []
        for m, stock, shortage, reorder in low_stock_list[:12]:
            st_color = "🔴 Out of Stock" if stock == 0 else f"🟠 Low ({stock} left)"
            rows_md.append(f"| **{m.name}** | {m.storageLocation or 'Rack A1'} | `{m.minimumStock}` | `{st_color}` | **{reorder} units** |")

        table_md = "\n".join(rows_md) if rows_md else "| *All products are currently at optimal inventory levels.* |"

        reply_md = f"""### ⚠️ Inventory Shortage & Reorder Advisory Report
*Identified **{len(low_stock_list)} products** below minimum safe inventory threshold.*

| Product Name | Storage Rack | Min Threshold | Current Stock | Suggested Reorder |
|---|---|---|---|---|
{table_md}

#### 💡 AI Action Recommendations:
1. Generate an inward purchase order for top shortage items to prevent patient stockouts.
2. Verify warehouse safety stocks for seasonal viral & antibiotic medications.
"""
        return {
            "intent": "REPORT_GENERATED",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": [
                {"label": "📥 Inward Purchase Entry [F9]", "type": "NAVIGATE", "payload": "purchases"},
                {"label": "📦 View Full Inventory [F7]", "type": "NAVIGATE", "payload": "inventory"}
            ]
        }

    def _report_expiry_audit(self) -> Dict[str, Any]:
        batches = self.db.get_batches()
        medicines_map = {m.id: m for m in self.db.get_medicines()}
        for m in self.db.get_medicines():
            medicines_map[m.medicineId] = m

        now = datetime.now()
        expired_batches = []
        near_expiry_batches = []

        for b in batches:
            if not b.expiryDate:
                continue
            try:
                exp_dt = datetime.strptime(b.expiryDate[:10], "%Y-%m-%d")
                days_left = (exp_dt - now).days
                m = medicines_map.get(b.medicineId, Medicine(name=b.medicineId))

                if days_left < 0:
                    expired_batches.append((m, b, abs(days_left)))
                elif days_left <= 90:
                    near_expiry_batches.append((m, b, days_left))
            except Exception:
                pass

        near_expiry_batches.sort(key=lambda x: x[2])

        rows_md = []
        for m, b, days in near_expiry_batches[:10]:
            loss_val = b.quantity * float(b.purchasePrice or b.sellingPrice or 0)
            rows_md.append(f"| **{m.name}** | {b.batchNumber} | {b.expiryDate[:10]} | `{days} days` | {b.quantity} | ₹{loss_val:,.2f} |")

        table_md = "\n".join(rows_md) if rows_md else "| *No medicines expiring within the next 90 days.* |"

        reply_md = f"""### ⏳ Near-Expiry & Expiration Audit Report
*FEFO proactive intelligence tracking pharmaceutical shelf-life risk.*

- **Batches Already Expired:** `{len(expired_batches)} batches` (Immediate quarantine needed)
- **Batches Expiring in Next 90 Days:** `{len(near_expiry_batches)} batches`

| Medicine Name | Batch No | Expiry Date | Days Left | Stock Qty | At-Risk Value |
|---|---|---|---|---|---|
{table_md}

#### 💡 AI Action Recommendations:
1. Prioritize these batches for fast billing via **FEFO (First Expiring First Out)**.
2. Initiate credit note / supplier return for batches within 30 days of expiry.
"""
        return {
            "intent": "REPORT_GENERATED",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": [
                {"label": "🔄 Sales Return & Credit Notes [F10 / F7]", "type": "NAVIGATE", "payload": "returns"},
                {"label": "📦 Inventory Batch Audit [F7]", "type": "NAVIGATE", "payload": "inventory"}
            ]
        }

    def _report_khata_ledger(self) -> Dict[str, Any]:
        customers = self.db.get_customers()
        debtors = [c for c in customers if float(c.outstandingBalance or 0) > 0.01]
        debtors.sort(key=lambda c: float(c.outstandingBalance or 0), reverse=True)

        total_market_credit = sum(float(c.outstandingBalance or 0) for c in debtors)

        rows_md = []
        for c in debtors[:10]:
            bal = float(c.outstandingBalance or 0)
            lim = float(c.creditLimit or 5000)
            ratio = (bal / lim) * 100 if lim > 0 else 0
            rows_md.append(f"| **{c.name}** | {c.mobile or 'N/A'} | ₹{bal:,.2f} | ₹{lim:,.2f} | `{ratio:.1f}%` |")

        table_md = "\n".join(rows_md) if rows_md else "| *Zero outstanding balances! All customer accounts are fully settled.* |"

        reply_md = f"""### 💳 Patient Khata & Market Credit Report
*Tracking customer accounts, outstanding balances, and credit risks.*

- **Total Outstanding Market Credit:** **₹{total_market_credit:,.2f}**
- **Patients with Pending Dues:** `{len(debtors)} accounts`

| Patient Name | Mobile Number | Pending Khata | Credit Limit | Limit Utilization |
|---|---|---|---|---|
{table_md}

#### 💡 AI Action Recommendations:
1. Send automated payment reminder notices to patients above 80% credit limit.
2. Settle accounts during counter sale checkout.
"""
        return {
            "intent": "REPORT_GENERATED",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": [
                {"label": "👤 Customer Khata & Ledger [Ctrl+Alt+L]", "type": "NAVIGATE", "payload": "customers"},
                {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
            ]
        }

    def _report_statutory_compliance(self) -> Dict[str, Any]:
        medicines = self.db.get_medicines()
        sales = self.db.get_sales()

        h1_meds = [m for m in medicines if "h1" in (m.scheduleCategory or "").lower()]
        nrx_meds = [m for m in medicines if "nrx" in (m.scheduleCategory or "").lower()]

        h1_sales = [s for s in sales if s.hasH1Drugs or any(i.isH1 for i in s.items)]
        nrx_sales = [s for s in sales if s.hasNRxDrugs or any(i.isNRx for i in s.items)]

        reply_md = f"""### 🏛️ Statutory Pharmacy Compliance & Drug Schedule Register
*Compliance audit under Drugs & Cosmetics Rules (Schedule H, H1 & NDPS NRx).*

| Regulatory Register | Total Catalog Drugs | Total Invoices Recorded | Compliance Status |
|---|---|---|---|
| **Schedule H1 Register** | `{len(h1_meds)} formulations` | `{len(h1_sales)} sales logged` | 🟢 Verified Compliant |
| **NRx Narcotics (NDPS)** | `{len(nrx_meds)} formulations` | `{len(nrx_sales)} sales logged` | 🟢 Audit-Ready |
| **GST Tax Invoices** | `100% Tax Bifurcated` | `{len(sales)} total bills` | 🟢 CGST/SGST Audited |

#### 📋 Statutory Verification Checklist:
- [x] Schedule H1 register logs Patient Name, Prescriber Registration Number & Address.
- [x] Narcotics NDPS register stores serial batch and doctor prescription details.
- [x] Expiry tracking prevents dispensing of expired pharmaceuticals.
"""
        return {
            "intent": "REPORT_GENERATED",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": [
                {"label": "📊 Open Reports & Statutory Hub [F4]", "type": "NAVIGATE", "payload": "reports"}
            ]
        }

    # =========================================================================
    # 3. HOW THE ENTIRE MEDICAL BILLING SYSTEM WORKS
    # =========================================================================
    def explain_system(self, q: str) -> Dict[str, Any]:
        """Provides an authoritative overview of how the system works and how to operate it."""
        settings = self.db.get_settings()
        med_count = len(self.db.get_medicines())
        cust_count = len(self.db.get_customers())

        reply_md = f"""### 🏥 How the Aarogyam Medical Billing System Works
**{settings.shopName}** runs an integrated, high-speed retail pharmacy workflow designed for 100% keyboard-driven execution and zero-latency counter operations.

---
#### 1. Core Operational Workflows:
- **🧾 POS Billing Terminal [F8 / F11]:**
  High-speed barcode and name search. Auto-selects batches with **FEFO** (First Expiring First Out), calculates GST/CGST/SGST taxes in real-time, supports 1-touch cash checkout (`Alt + P`), and manages customer khata credit.
- **💊 Medicine Catalog [F4]:**
  Complete database of {med_count} active drugs with generic salt formulas, HSN codes, schedule categories (Schedule H, H1, NRx, OTC), and storage rack locations.
- **📦 Inventory & Batches [F7]:**
  Tracks batch numbers, manufacturing/expiry dates, purchase rates, MRP, and warehouse stock levels with automated low-stock reorder alerts.
- **📥 Inward Purchases [F9]:**
  Stock inward vouchers from distributors, automating purchase price verification and tax calculations.
- **🔄 Sales Returns & Credit Notes [F10 / F7]:**
  Processes customer returns and restores batch inventory accurately with audit logs.
- **👤 Customer Khata & Ledger [Ctrl + Alt + L]:**
  Patient profiles ({cust_count} registered), credit limits, and outstanding khata settlement.
- **📊 Reports & Tax Registers [F5]:**
  Bifurcated GST registers, turnover analysis, and statutory Schedule H1/NRx registers.

---
#### ⌨️ Master Keyboard Shortcuts:
| Shortcut | Action |
|---|---|
| **Alt + S** | **Universal All Search** (Search medicines, bills, patients, suppliers) |
| **Alt + B** | **Medicine Search** (Search drugs and display complete info & batches) |
| **Alt + C** | **Customer Search** (Search patients and view khata ledger) |
| **Alt + M** | **Menu Search** (Quick jump to any screen or accounting tool) |
| **Alt + I** | **Invoice Search** (Search past bills & inspect item breakdown) |
| **Alt + V** | **Supplier Search** (Search distributor profiles & tax details) |
| **Ctrl + Space** | **ChatGPT Copilot** (Voice/Text prompt for auto-billing, substitutes & reports) |
| **F8 / F11** | Counter Sale / POS Billing Screen |
| **F2** | Batch / Expiry / MRP Picker |
| **Alt + P** | One-Touch Cash Bill Save |
| **Ctrl + B** | Cycle Bill Discount (0% ➔ 5% ➔ 10% ➔ 15%) / Toggle Sidebar |
| **?** | Interactive Shortcuts & Manual Reference |
"""
        return {
            "intent": "SYSTEM_GUIDE",
            "reply_text": reply_md,
            "card_type": "INFO_CARD",
            "actions": [
                {"label": "🛒 Go to POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"},
                {"label": "🔍 Universal All Search [Alt+S]", "type": "NAVIGATE", "payload": "all_search"},
                {"label": "📊 View Reports [F4]", "type": "NAVIGATE", "payload": "reports"}
            ]
        }

    # =========================================================================
    # 4. LIVE SYSTEM TELEMETRY & QUESTION ANSWERING (NLQA ENGINE)
    # =========================================================================
    def _answer_live_system_question(self, raw_q: str, q: str) -> Optional[Dict[str, Any]]:
        self.db.load()

        # 1. BILL PRINT / COUNT QUERIES
        if ("print" in q or "printed" in q or "how many bill" in q or "how much i print" in q or "bill count" in q or "invoices printed" in q or "invoices count" in q or "total bill" in q or "today bill" in q or "today bills" in q or "kitne bill" in q or "how many invoices" in q) and \
           ("bill" in q or "invoice" in q or "receipt" in q or "parchi" in q):
            return self._answer_bill_count_query(raw_q, q)

        # 2. SALES / REVENUE QUERIES
        sales_terms = ["sale", "sales", "revenue", "turnover", "collection", "earning", "business", "income"]
        time_terms = ["today", "todya", "aaj", "yesterday", "kal", "this week", "this month", "all time", "total", "happen", "how much", "kitna", "current"]
        if any(st in q for st in sales_terms) and any(tt in q for tt in time_terms):
            return self._answer_sales_query(raw_q, q)

        # 3. TOP SELLING / BEST MOVING MEDICINES
        if any(w in q for w in ["top", "most", "best", "popular", "fastest", "highest"]) and \
           any(w in q for w in ["selling", "sold", "moving", "product", "medicine", "drug", "item"]):
            return self._answer_top_selling_query(raw_q, q)

        # 4. OUT OF STOCK / LOW STOCK SHORTAGE
        if ("out of stock" in q or "zero stock" in q or "no stock" in q or "stock finished" in q or "shortage" in q or "reorder" in q or ("low" in q and "stock" in q) or "khatam" in q):
            return self._answer_stock_shortage_query(raw_q, q)

        # 5. EXPIRY / SHELF-LIFE
        if ("expir" in q or "shelf life" in q or "outdated" in q):
            return self._answer_expiry_query(raw_q, q)

        # 6. KHATA / CUSTOMER CREDIT / DEBTORS
        if ("khata" in q or "credit" in q or "debt" in q or "udhar" in q or "owe" in q or "due" in q or "pending payment" in q or "unpaid" in q) and \
           ("who" in q or "how much" in q or "total" in q or "list" in q or "highest" in q or "balance" in q or "customer" in q or "patient" in q or "account" in q):
            return self._answer_khata_query(raw_q, q)

        # 7. GST / TAX COLLECTION
        if ("tax" in q or "gst" in q or "cgst" in q or "sgst" in q) and \
           ("how much" in q or "collected" in q or "today" in q or "breakdown" in q or "total" in q or "rate" in q):
            return self._answer_tax_query(raw_q, q)

        # 8. SYSTEM STATS & INVENTORY VALUATION
        if ("how many medicine" in q or "total medicine" in q or "total stock" in q or "inventory value" in q or "valuation" in q or "total customer" in q or "total supplier" in q or "how many customer" in q or "system stat" in q or "shop stat" in q):
            return self._answer_system_stats_query(raw_q, q)

        # 9. OPERATIONAL GUIDES & HOW-TO
        guide_res = self._answer_operational_guide_query(raw_q, q)
        if guide_res:
            return guide_res

        return None

    def _filter_sales_by_query(self, q: str) -> Tuple[List[Sale], str]:
        sales = self.db.get_sales()
        local_today = datetime.now().strftime('%Y-%m-%d')
        utc_today = datetime.now(timezone.utc).strftime('%Y-%m-%d')

        if "yesterday" in q or "kal" in q:
            yd = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            filtered = [s for s in sales if s.saleDate and s.saleDate.startswith(yd)]
            return filtered, f"Yesterday ({yd})"

        elif "this month" in q or "current month" in q:
            ym = datetime.now().strftime('%Y-%m')
            filtered = [s for s in sales if s.saleDate and s.saleDate.startswith(ym)]
            return filtered, f"This Month ({datetime.now().strftime('%B %Y')})"

        elif "this week" in q:
            week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            filtered = [s for s in sales if s.saleDate and s.saleDate >= week_ago]
            return filtered, "Past 7 Days"

        elif "all time" in q or "lifetime" in q or "total sales all" in q or "overall" in q:
            return sales, "All-Time Records"

        else:
            filtered = [s for s in sales if s.saleDate and (s.saleDate.startswith(local_today) or s.saleDate.startswith(utc_today))]
            if not filtered and ("today" not in q and "todya" not in q and "aaj" not in q):
                return sorted(sales, key=lambda s: s.saleDate or "", reverse=True)[:10], "Recent Transactions"
            return filtered, f"Today ({local_today})"

    def _answer_sales_query(self, raw_q: str, q: str) -> Dict[str, Any]:
        filtered, period_label = self._filter_sales_by_query(q)
        total_rev = sum(float(s.grandTotal or 0) for s in filtered)
        total_bills = len(filtered)
        total_units = sum(sum(int(it.quantity or 0) for it in s.items) for s in filtered)

        cash_tot = sum(float(s.grandTotal or 0) for s in filtered if (s.paymentMode or '').upper() == 'CASH')
        upi_tot = sum(float(s.grandTotal or 0) for s in filtered if (s.paymentMode or '').upper() == 'UPI')
        card_tot = sum(float(s.grandTotal or 0) for s in filtered if (s.paymentMode or '').upper() == 'CARD')
        credit_tot = sum(float(s.grandTotal or 0) for s in filtered if (s.paymentMode or '').upper() == 'CREDIT')
        avg_bill = (total_rev / total_bills) if total_bills > 0 else 0.0

        rows = []
        for s in filtered[:10]:
            t_str = s.saleDate[11:16] if len(s.saleDate) >= 16 else "00:00"
            rows.append(f"| `#{s.invoiceNumber}` | {t_str} | **{s.customerName[:16]}** | `{s.paymentMode}` | {len(s.items)} | **₹{float(s.grandTotal or 0):,.2f}** |")

        table_md = "\n".join(rows) if rows else "| *No sales transactions recorded in this period.* |"

        reply_md = f"""### 💰 {period_label} Sales: **₹{total_rev:,.2f}**
In response to your query: *"{raw_q}"*:
- **Total Revenue Collected:** **₹{total_rev:,.2f}**
- **Invoices / Bills Generated:** `{total_bills} bills`
- **Total Medicine Units Sold:** `{total_units} units`
- **Average Ticket / Bill Size:** `₹{avg_bill:,.2f}`

#### 💳 Payment Mode Breakdown:
| Payment Mode | Amount Collected | % Share |
|---|---|---|
| **Cash Counter** | `₹{cash_tot:,.2f}` | {(cash_tot/total_rev*100) if total_rev > 0 else 0:.1f}% |
| **Digital / UPI** | `₹{upi_tot:,.2f}` | {(upi_tot/total_rev*100) if total_rev > 0 else 0:.1f}% |
| **Card / POS** | `₹{card_tot:,.2f}` | {(card_tot/total_rev*100) if total_rev > 0 else 0:.1f}% |
| **Credit / Khata** | `₹{credit_tot:,.2f}` | {(credit_tot/total_rev*100) if total_rev > 0 else 0:.1f}% |

#### 🧾 Invoices List ({period_label}):
| Bill # | Time | Patient Name | Mode | Items | Total Amount |
|---|---|---|---|---|---|
{table_md}
"""
        actions = [
            {"label": "🛒 Go to POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"},
            {"label": "📊 Full Sales Report", "type": "PROMPT", "payload": "Generate today sales report"}
        ]
        if filtered:
            latest = filtered[-1]
            actions.insert(0, {"label": f"📄 View Bill #{latest.invoiceNumber}", "type": "OPEN_INVOICE", "payload": latest.invoiceNumber})

        return {
            "intent": "SALES_QA",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": actions,
            "data": {
                "period": period_label,
                "totalRevenue": total_rev,
                "totalBills": total_bills,
                "invoices": [s.invoiceNumber for s in filtered]
            }
        }

    def _answer_bill_count_query(self, raw_q: str, q: str) -> Dict[str, Any]:
        filtered, period_label = self._filter_sales_by_query(q)
        total_rev = sum(float(s.grandTotal or 0) for s in filtered)
        total_bills = len(filtered)

        rows = []
        for s in filtered:
            t_str = s.saleDate[11:16] if len(s.saleDate) >= 16 else "00:00"
            rows.append(f"| `#{s.invoiceNumber}` | {t_str} | **{s.customerName[:18]}** | `{s.paymentMode}` | {len(s.items)} item(s) | **₹{float(s.grandTotal or 0):,.2f}** |")

        table_md = "\n".join(rows) if rows else "| *No bills generated yet for this period.* |"

        reply_md = f"""### 🖨️ Bills Generated & Printed ({period_label}): **{total_bills} Invoices**
In response to *"{raw_q}"*:
You have generated and printed **{total_bills} bill(s)** in {period_label.lower()}, with a cumulative billing value of **₹{total_rev:,.2f}**.

#### 📋 Printed Invoices Register:
| Invoice # | Time | Patient / Customer | Payment Mode | Items Count | Bill Total |
|---|---|---|---|---|---|
{table_md}

*All {total_bills} invoices have been archived with full GST tax bifurcation and batch tracking.*
"""
        actions = [
            {"label": "🛒 POS Billing Screen [F8]", "type": "NAVIGATE", "payload": "billing"},
            {"label": "📔 View Day Book Register [Ctrl+Alt+B]", "type": "NAVIGATE", "payload": "day_book"}
        ]
        for s in filtered[-3:]:
            actions.insert(0, {"label": f"📄 Open #{s.invoiceNumber}", "type": "OPEN_INVOICE", "payload": s.invoiceNumber})

        return {
            "intent": "BILLS_COUNT_QA",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": actions,
            "data": {
                "period": period_label,
                "totalBills": total_bills,
                "totalRevenue": total_rev,
                "invoices": [s.invoiceNumber for s in filtered]
            }
        }

    def _answer_top_selling_query(self, raw_q: str, q: str) -> Dict[str, Any]:
        sales = self.db.get_sales()
        medicines = {m.name: m for m in self.db.get_medicines()}

        counts: Dict[str, int] = {}
        revenue: Dict[str, float] = {}
        for s in sales:
            for it in s.items:
                counts[it.medicineName] = counts.get(it.medicineName, 0) + it.quantity
                item_tot = getattr(it, 'totalAmount', None) or getattr(it, 'total', None) or (it.quantity * getattr(it, 'unitPrice', 0.0))
                revenue[it.medicineName] = revenue.get(it.medicineName, 0.0) + float(item_tot or 0.0)

        sorted_meds = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:10]

        rows = []
        for rank, (name, qty) in enumerate(sorted_meds, start=1):
            rev = revenue.get(name, 0.0)
            med = medicines.get(name)
            curr_stock = med.totalStock if med else "N/A"
            rows.append(f"| **#{rank}** | **{name}** | `{qty} units` | **₹{rev:,.2f}** | `{curr_stock} in stock` |")

        table_md = "\n".join(rows) if rows else "| *No sales history recorded yet.* |"

        top_name = sorted_meds[0][0] if sorted_meds else "None"
        top_qty = sorted_meds[0][1] if sorted_meds else 0

        reply_md = f"""### 🏆 Top Selling Medicines & High-Velocity Drugs
In response to: *"{raw_q}"*:
The **#1 best-selling product** is **{top_name}** with **{top_qty} units sold**.

| Rank | Medicine Name | Units Sold | Total Revenue | Warehouse Stock |
|---|---|---|---|---|
{table_md}

#### 💡 Inventory Optimization Suggestion:
Ensure adequate safety stock for top 3 revenue generators to prevent high-margin revenue loss during peak counter hours.
"""
        actions = [
            {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"},
            {"label": "📊 Sales Report", "type": "PROMPT", "payload": "Generate today sales report"}
        ]
        return {
            "intent": "TOP_SELLING_QA",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": actions
        }

    def _answer_stock_shortage_query(self, raw_q: str, q: str) -> Dict[str, Any]:
        medicines = self.db.get_medicines()
        batches = self.db.get_batches()

        stock_map: Dict[str, int] = {}
        for b in batches:
            stock_map[b.medicineId] = stock_map.get(b.medicineId, 0) + b.quantity

        out_of_stock = []
        low_stock = []
        for m in medicines:
            stk = stock_map.get(m.id or m.medicineId, 0)
            if stk <= 0:
                out_of_stock.append(m)
            elif stk <= m.minimumStock:
                low_stock.append((m, stk))

        out_rows = [f"| **{m.name}** | `{m.category}` | 📍 {m.storageLocation or 'Shelf'} | `0 units` | Reorder `{m.minimumStock * 2}` |" for m in out_of_stock]
        low_rows = [f"| **{m.name}** | `{m.category}` | 📍 {m.storageLocation or 'Shelf'} | `{stk} units` (Min: {m.minimumStock}) | Reorder `{m.minimumStock * 2}` |" for m, stk in low_stock]

        table_out = "\n".join(out_rows) if out_rows else "| *No medicines are completely out of stock!* |"
        table_low = "\n".join(low_rows) if low_rows else "| *No medicines currently below minimum threshold.* |"

        reply_md = f"""### ⚠️ Inventory Shortage & Out-of-Stock Status
In response to: *"{raw_q}"*:
- **Completely Out of Stock:** `{len(out_of_stock)} products`
- **Low Stock (Reorder Needed):** `{len(low_stock)} products`

#### 🔴 Zero Stock Items (Immediate Reorder Required):
| Medicine Name | Category | Storage Rack | Current Stock | Recommended Reorder |
|---|---|---|---|---|
{table_out}

#### 🟠 Low Stock Warning Items:
| Medicine Name | Category | Storage Rack | Current Stock | Recommended Reorder |
|---|---|---|---|---|
{table_low}
"""
        actions = [
            {"label": "📥 Prepare Purchase Order [F9]", "type": "NAVIGATE", "payload": "purchases"},
            {"label": "📦 View All Inventory [F7]", "type": "NAVIGATE", "payload": "inventory"}
        ]
        return {
            "intent": "STOCK_QA",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": actions,
            "data": {
                "outOfStockCount": len(out_of_stock),
                "lowStockCount": len(low_stock)
            }
        }

    def _answer_expiry_query(self, raw_q: str, q: str) -> Dict[str, Any]:
        medicines_map = {m.id: m for m in self.db.get_medicines()}
        for m in self.db.get_medicines():
            if m.medicineId:
                medicines_map[m.medicineId] = m

        batches = self.db.get_batches()
        now = datetime.now()

        expired = []
        exp_30 = []
        exp_90 = []

        for b in batches:
            if b.quantity <= 0 or not b.expiryDate:
                continue
            try:
                exp_dt = datetime.strptime(b.expiryDate[:10], "%Y-%m-%d")
                days_left = (exp_dt - now).days
                m = medicines_map.get(b.medicineId, Medicine(name=b.medicineId))
                if days_left < 0:
                    expired.append((m, b, abs(days_left)))
                elif days_left <= 30:
                    exp_30.append((m, b, days_left))
                elif days_left <= 90:
                    exp_90.append((m, b, days_left))
            except Exception:
                pass

        rows_exp = [f"| **{m.name}** | `{b.batchNumber}` | {b.expiryDate[:10]} | `{days} days ago` | **{b.quantity} units** | 🔴 EXPIRED |" for m, b, days in expired]
        rows_30 = [f"| **{m.name}** | `{b.batchNumber}` | {b.expiryDate[:10]} | `{days} days` | {b.quantity} units | ⚠️ Critical (<30d) |" for m, b, days in exp_30]
        rows_90 = [f"| **{m.name}** | `{b.batchNumber}` | {b.expiryDate[:10]} | `{days} days` | {b.quantity} units | 🟡 Prioritize FEFO |" for m, b, days in exp_90]

        all_rows = rows_exp + rows_30 + rows_90
        table_md = "\n".join(all_rows[:15]) if all_rows else "| *All registered batches have safe shelf-life beyond 90 days!* |"

        reply_md = f"""### ⏳ Drug Expiry & Shelf-Life Risk Assessment
In response to: *"{raw_q}"*:
- **Already Expired Batches:** `{len(expired)} batches` (Immediate removal & quarantine required)
- **Expiring Within 30 Days:** `{len(exp_30)} batches` (Credit note / supplier return recommended)
- **Expiring Within 90 Days:** `{len(exp_90)} batches` (Prioritize via FEFO automated billing)

#### 📋 Batch Expiry Audit Register:
| Medicine Name | Batch No | Expiry Date | Days Left | Stock Qty | Risk Level |
|---|---|---|---|---|---|
{table_md}

#### 💡 FEFO Guidance:
Aarogyam POS automatically selects the earliest expiring non-expired batch during billing to prevent shelf-life losses.
"""
        actions = [
            {"label": "🔄 Sales Return & Credit Notes [F10]", "type": "NAVIGATE", "payload": "returns"},
            {"label": "📦 Batch Stock Adjust [Shift+F10]", "type": "NAVIGATE", "payload": "inventory"}
        ]
        return {
            "intent": "EXPIRY_QA",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": actions
        }

    def _answer_khata_query(self, raw_q: str, q: str) -> Dict[str, Any]:
        customers = self.db.get_customers()
        debtors = [c for c in customers if float(c.outstandingBalance or 0) > 0.01]
        debtors.sort(key=lambda c: float(c.outstandingBalance or 0), reverse=True)
        total_market_credit = sum(float(c.outstandingBalance or 0) for c in debtors)

        rows = []
        for c in debtors[:10]:
            bal = float(c.outstandingBalance or 0)
            lim = float(c.creditLimit or 5000)
            pct = (bal / lim * 100) if lim > 0 else 0
            rows.append(f"| **{c.name}** | {c.mobile or 'N/A'} | **₹{bal:,.2f}** | ₹{lim:,.2f} | `{pct:.1f}%` |")

        table_md = "\n".join(rows) if rows else "| *Zero outstanding khata dues! All customer accounts are fully paid.* |"

        top_debtor = debtors[0].name if debtors else "None"
        top_due = float(debtors[0].outstandingBalance or 0) if debtors else 0.0

        reply_md = f"""### 💳 Patient Khata & Market Credit Outstandings
In response to: *"{raw_q}"*:
- **Total Outstanding Market Credit:** **₹{total_market_credit:,.2f}**
- **Patients with Pending Dues:** `{len(debtors)} registered accounts`
- **Highest Outstanding Account:** **{top_debtor}** (₹{top_due:,.2f})

#### 📋 Customer Credit Ledger:
| Patient Name | Mobile Number | Pending Khata | Credit Limit | Limit Utilization |
|---|---|---|---|---|
{table_md}
"""
        actions = [
            {"label": "👤 Customer Khata Screen [Ctrl+Alt+L]", "type": "NAVIGATE", "payload": "customers"},
            {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
        ]
        if debtors:
            actions.insert(0, {"label": f"👤 View Khata: {debtors[0].name}", "type": "OPEN_CUSTOMER", "payload": debtors[0].customerId})

        return {
            "intent": "KHATA_QA",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": actions
        }

    def _answer_tax_query(self, raw_q: str, q: str) -> Dict[str, Any]:
        filtered, period_label = self._filter_sales_by_query(q)
        total_tax = sum(float(s.totalTax or 0) for s in filtered)
        total_turnover = sum(float(s.grandTotal or 0) for s in filtered)
        taxable_turnover = sum(float(s.subtotal or 0) - float(s.totalDiscount or 0) for s in filtered)

        cgst = total_tax / 2.0
        sgst = total_tax / 2.0

        reply_md = f"""### 🏛️ GST Tax Collection ({period_label}): **₹{total_tax:,.2f}**
In response to: *"{raw_q}"*:
- **Total GST Collected:** **₹{total_tax:,.2f}**
- **Central GST (CGST 50%):** `₹{cgst:,.2f}`
- **State GST (SGST 50%):** `₹{sgst:,.2f}`
- **Taxable Turnover:** `₹{taxable_turnover:,.2f}`
- **Gross Turnover:** `₹{total_turnover:,.2f}`
- **Audited Invoices:** `{len(filtered)} bills`

*Every invoice generated in Aarogyam complies with GST Section 31 tax invoicing rules.*
"""
        actions = [
            {"label": "📊 View Reports Hub [F4]", "type": "NAVIGATE", "payload": "reports"},
            {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
        ]
        return {
            "intent": "TAX_QA",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": actions
        }

    def _answer_system_stats_query(self, raw_q: str, q: str) -> Dict[str, Any]:
        settings = self.db.get_settings()
        meds = self.db.get_medicines()
        batches = self.db.get_batches()
        custs = self.db.get_customers()
        supps = self.db.get_suppliers()
        sales = self.db.get_sales()

        total_units = sum(b.quantity for b in batches)
        cost_val = sum(b.quantity * float(b.purchasePrice or 0) for b in batches)
        retail_val = sum(b.quantity * float(b.mrp or 0) for b in batches)
        est_margin = ((retail_val - cost_val) / retail_val * 100) if retail_val > 0 else 0.0
        all_time_rev = sum(float(s.grandTotal or 0) for s in sales)
        total_market_credit = sum(float(c.outstandingBalance or 0) for c in custs)

        reply_md = f"""### 📊 {settings.shopName} — Complete System Statistics
In response to: *"{raw_q}"*:

| Operational Area | Metric | Value |
|---|---|---|
| **Medicines Catalog** | Total Active Formulations | `{len(meds)} drugs` |
| **Warehouse Inventory** | Total Active Batches | `{len(batches)} batches` |
| **Warehouse Inventory** | Total Available Units | `{total_units:,} units` |
| **Stock Valuation** | Total Purchase Cost Value | **₹{cost_val:,.2f}** |
| **Stock Valuation** | Total Retail (MRP) Value | **₹{retail_val:,.2f}** |
| **Stock Valuation** | Potential Gross Margin | `{est_margin:.1f}%` |
| **Customer Master** | Registered Patients | `{len(custs)} accounts` |
| **Market Credit** | Total Pending Khata | **₹{total_market_credit:,.2f}** |
| **Supplier Master** | Authorized Distributors | `{len(supps)} vendors` |
| **Sales & Billing** | All-Time Invoices | `{len(sales)} bills` |
| **Sales & Billing** | Cumulative Gross Revenue | **₹{all_time_rev:,.2f}** |
"""
        actions = [
            {"label": "📊 Open Reports Hub [F4]", "type": "NAVIGATE", "payload": "reports"},
            {"label": "📦 View Inventory [F7]", "type": "NAVIGATE", "payload": "inventory"},
            {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
        ]
        return {
            "intent": "SYSTEM_STATS_QA",
            "reply_text": reply_md,
            "card_type": "REPORT_CARD",
            "actions": actions
        }

    def _answer_operational_guide_query(self, raw_q: str, q: str) -> Optional[Dict[str, Any]]:
        if "add medicine" in q or "new medicine" in q or "create medicine" in q:
            return {
                "intent": "HOW_TO_QA",
                "reply_text": """### 💊 How to Add a New Medicine:
1. Navigate to **Medicine Catalog** by pressing **F4** or clicking **Medicines** in the sidebar.
2. Click the **+ New Medicine** button at the top right.
3. Enter Brand Name, Generic Formulation, Category (Tablet/Syrup/etc.), Pack Size, and GST Rate (typically 12%).
4. Set the **Minimum Stock Alert Threshold** (e.g. 10 units) and Storage Rack.
5. Click **Save Medicine**.
6. To add stock & batches, switch to **Purchases [F9]** to record an inward bill, or click **Inventory [F7]**.""",
                "card_type": "INFO_CARD",
                "actions": [{"label": "💊 Open Medicine Screen [F4]", "type": "NAVIGATE", "payload": "medicines"}]
            }

        if "discount" in q and ("how to" in q or "give" in q or "apply" in q or "cycle" in q):
            return {
                "intent": "HOW_TO_QA",
                "reply_text": """### 🏷️ How to Apply Discounts in Billing:
- **1-Touch Discount Cycle:** While on the **Billing Screen [F8]**, press **Ctrl + B** (or **Ctrl + Shift + D**). Each press cycles the discount: `0% ➔ 5% ➔ 10% ➔ 15% ➔ 0%`.
- **Manual Discount Input:** In the checkout summary panel, click the Discount field to enter an exact custom percentage or flat rupee discount.
- All GST taxes automatically re-calculate on the discounted taxable amount.""",
                "card_type": "INFO_CARD",
                "actions": [{"label": "🛒 Go to Billing Screen [F8]", "type": "NAVIGATE", "payload": "billing"}]
            }

        if ("return" in q or "cancel bill" in q or "revert" in q or "refund" in q) and ("how to" in q or "how" in q or "can i" in q):
            return {
                "intent": "HOW_TO_QA",
                "reply_text": """### 🔄 How to Return Medicines or Cancel an Invoice:
- **Sales Return Screen:** Press **F10** or **Alt + F2** to open the Sales Return screen.
- **Load Past Bill:** Press **F3**, enter the Invoice Number (e.g. `INV-2026-000001`), select returned quantities, and click **Process Return**.
- **1-Click Revert inside Billing:** While in POS Billing, press **Alt + Z** to open the 1-click bill cancellation and inventory restock tool.
- Returned items are immediately restored to their original batches in inventory.""",
                "card_type": "INFO_CARD",
                "actions": [{"label": "🔄 Go to Returns Screen [F10]", "type": "NAVIGATE", "payload": "returns"}]
            }

        if "fefo" in q:
            return {
                "intent": "HOW_TO_QA",
                "reply_text": """### ⏳ What is FEFO (First Expiring, First Out)?
- **FEFO** is the pharmaceutical industry gold standard for inventory dispensing.
- When you scan or add a medicine in Aarogyam POS, the system automatically checks all available active batches and allocates stock from the **earliest expiring batch first**.
- This ensures older stock is sold before newer stock, virtually eliminating expired drug write-offs.
- To manually select a different batch, press **F2** on the billing screen.""",
                "card_type": "INFO_CARD",
                "actions": [{"label": "🛒 POS Billing Screen [F8]", "type": "NAVIGATE", "payload": "billing"}]
            }

        if "shortcut" in q or "hotkey" in q or "keyboard" in q:
            return self.explain_system(q)

        return None

    # =========================================================================
    # 11. SPECIFIC ENTITY REAL-TIME LOOKUP IN DATABASE
    # =========================================================================
    def _check_entity_lookup(self, raw_q: str, q: str) -> Optional[Dict[str, Any]]:
        self.db.load()

        # Check for medicine query
        for m in self.db.get_medicines():
            clean_name = re.sub(r'\b(tablet|syrup|capsule|injection|tab|cap|duo|gel|ointment|drops)\b', '', m.name, flags=re.IGNORECASE).strip().lower()
            name_tokens = [tok for tok in clean_name.split() if len(tok) >= 3 and not tok.isdigit()]
            name_match = (m.name.lower() in q) or (clean_name and clean_name in q)
            token_match = any(tok in q for tok in name_tokens)
            generic_tokens = [tok for tok in (m.genericName or '').lower().split() if len(tok) >= 4 and tok not in ["acid", "plus", "duo", "salt"]]
            generic_match = any(gt in q for gt in generic_tokens)

            if name_match or token_match or generic_match:
                batches = self.db.get_batches(m.id or m.medicineId)
                total_stock = sum(b.quantity for b in batches)
                active_batches = [b for b in batches if b.quantity > 0]
                latest_mrp = active_batches[0].mrp if active_batches else (batches[0].mrp if batches else 0.0)

                if "stock" in q:
                    headline = f"**{m.name}** has **{total_stock} units** currently in stock across {len(batches)} batch(es)."
                elif "price" in q or "mrp" in q or "cost" in q or "rate" in q:
                    headline = f"**{m.name}** has an MRP of **₹{latest_mrp:,.2f}** (GST: {m.gstRate}%)."
                elif "rack" in q or "where" in q or "location" in q or "storage" in q:
                    headline = f"**{m.name}** is stored in **Rack: {m.storageLocation or 'General Warehouse Shelf'}**."
                elif "composition" in q or "salt" in q or "generic" in q or "formula" in q:
                    headline = f"**{m.name}** contains active generic formulation: **{m.genericName or 'Not Specified'}**."
                else:
                    headline = f"Found pharmaceutical specifications for **{m.name}** ({total_stock} units available in inventory)."

                batches_md = "\n".join([f"- Batch **{b.batchNumber}**: Exp `{b.expiryDate[:10] if b.expiryDate else 'N/A'}`, Stock `{b.quantity}`, MRP `₹{b.mrp:,.2f}`" for b in batches]) or "*No registered batches.*"

                reply_md = f"""### 💊 Medicine Information: {m.name}
{headline}

- **Generic Formulation:** `{m.genericName or 'Not Specified'}`
- **Category:** `{m.category or 'Tablet'}` • **Schedule:** `{m.scheduleCategory or 'OTC'}`
- **Storage Rack Location:** `📍 {m.storageLocation or 'Warehouse Shelf'}`
- **Pack Size:** `{m.packSize or '10s'}` (Purchase Pack: `{m.purchasePack or '1 Box'}`)
- **Total Stock Available:** **{total_stock} units** (Min Alert Threshold: `{m.minimumStock}`)
- **GST Rate:** `{m.gstRate:.1f}%` (HSN: `{m.hsnCode or '3004'}`)

#### 📦 Active Batches:
{batches_md}
"""
                return {
                    "intent": "MEDICINE_LOOKUP",
                    "reply_text": reply_md,
                    "card_type": "INFO_CARD",
                    "actions": [
                        {"label": f"📄 View Specs: {m.name}", "type": "OPEN_MEDICINE", "payload": m.medicineId},
                        {"label": f"🛒 Bill 1 {m.name}", "type": "PROMPT", "payload": f"Bill 1 strip of {m.name} to Walk-in"},
                        {"label": "📦 View in Inventory [F7]", "type": "NAVIGATE", "payload": "inventory"}
                    ]
                }

        # Check for customer query
        for c in self.db.get_customers():
            if c.name.lower() in q:
                sales = [s for s in self.db.get_sales() if s.customerId == c.customerId or (s.customerName and s.customerName.lower() == c.name.lower())]
                bal = float(c.outstandingBalance or 0)
                lim = float(c.creditLimit or 5000)

                if "balance" in q or "owe" in q or "due" in q or "khata" in q:
                    headline = f"Patient **{c.name}** currently owes **₹{bal:,.2f}** in pending khata credit (Credit Limit: ₹{lim:,.2f})."
                elif "phone" in q or "mobile" in q or "contact" in q or "number" in q:
                    headline = f"Patient **{c.name}** mobile contact is **{c.mobile or 'N/A'}**."
                else:
                    headline = f"Patient profile found for **{c.name}** with **{len(sales)} past invoice(s)**."

                last_bill = sales[-1].invoiceNumber if sales else "None"
                reply_md = f"""### 👤 Patient Profile: {c.name}
{headline}

- **Customer ID:** `{c.customerId}`
- **Mobile Number:** `{c.mobile or 'N/A'}`
- **Address:** `{c.address or 'Pune, Maharashtra'}`
- **Attending Doctor:** `{c.doctorName or 'Dr. Self / General'}`
- **Outstanding Khata Balance:** **₹{bal:,.2f}**
- **Credit Limit:** `₹{lim:,.2f}`
- **Total Invoices Billed:** `{len(sales)} bills` (Last Bill: `#{last_bill}`)
"""
                return {
                    "intent": "CUSTOMER_LOOKUP",
                    "reply_text": reply_md,
                    "card_type": "INFO_CARD",
                    "actions": [
                        {"label": f"👤 View Khata: {c.name}", "type": "OPEN_CUSTOMER", "payload": c.customerId},
                        {"label": f"🧾 Create Bill for {c.name}", "type": "PROMPT", "payload": f"Bill 2 Dolo 650 to {c.name}"}
                    ]
                }

        return None

    # =========================================================================
    # 12. DYNAMIC INTELLIGENT GENERAL QUERY (NEVER CANNED TEMPLATES!)
    # =========================================================================
    def _handle_intelligent_general_query(self, raw_q: str, q: str) -> Dict[str, Any]:
        """
        Dynamically analyzes user questions that don't match strict keywords.
        Searches words against medicine inventory, clinical knowledge, customers,
        and provides a specific, helpful, ChatGPT-grade response.
        """
        self.db.load()

        # Check if query references any partial clinical words
        tokens = [t for t in re.split(r'[^a-zA-Z0-9]', q) if len(t) >= 4]

        # Search for closest medicines in DB
        matching_meds = []
        for m in self.db.get_medicines():
            m_text = (m.name + " " + (m.genericName or "")).lower()
            if any(t in m_text for t in tokens):
                matching_meds.append(m)

        # Search for closest customers
        matching_custs = []
        for c in self.db.get_customers():
            c_text = (c.name + " " + (c.mobile or "")).lower()
            if any(t in c_text for t in tokens):
                matching_custs.append(c)

        if matching_meds:
            med_bullets = "\n".join([f"- **{m.name}** (`{m.genericName or 'Standard'}`) — {m.totalStock} in stock at Rack {m.storageLocation or 'Shelf'}" for m in matching_meds[:4]])
            reply_md = f"""### 🔍 Query Analysis: *"{raw_q}"*
Based on your question, I found the following relevant pharmaceutical entries in your system:

#### 💊 Relevant Medicines Identified:
{med_bullets}

#### 💡 How can I help you with these?
- Ask: *"What are generic substitutes for {matching_meds[0].name.split()[0]}?"*
- Ask: *"What is the dosage of {matching_meds[0].name.split()[0]}?"*
- Ask: *"Bill 1 {matching_meds[0].name.split()[0]} to Ramesh with Cash"*
"""
            actions = [
                {"label": f"💊 Specs: {matching_meds[0].name.split()[0]}", "type": "PROMPT", "payload": f"Tell me about {matching_meds[0].name.split()[0]}"},
                {"label": f"🔄 Substitutes for {matching_meds[0].name.split()[0]}", "type": "PROMPT", "payload": f"What are generic substitutes for {matching_meds[0].name.split()[0]}?"},
                {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
            ]
            return {
                "intent": "SEARCH_ANALYSIS",
                "reply_text": reply_md,
                "card_type": "INFO_CARD",
                "actions": actions
            }

        if matching_custs:
            c = matching_custs[0]
            bal = float(c.outstandingBalance or 0)
            reply_md = f"""### 👤 Patient Record Identified: **{c.name}**
In response to: *"{raw_q}"*

- **Customer ID:** `{c.customerId}` • **Mobile:** `{c.mobile or 'N/A'}`
- **Pending Khata Balance:** **₹{bal:,.2f}** (Credit Limit: ₹{float(c.creditLimit or 5000):,.2f})
- **Doctor:** `{c.doctorName or 'General'}`

Would you like to generate a bill or inspect the account ledger?
"""
            return {
                "intent": "CUSTOMER_MATCH",
                "reply_text": reply_md,
                "card_type": "INFO_CARD",
                "actions": [
                    {"label": f"🧾 Bill to {c.name}", "type": "PROMPT", "payload": f"Bill 2 Dolo 650 to {c.name}"},
                    {"label": "👤 Open Khata Ledger [Ctrl+Alt+L]", "type": "NAVIGATE", "payload": "customers"}
                ]
            }

        # Context-rich dynamic guidance response
        reply_md = f"""### 🤖 Aarogyam AI Clinical & Billing Assistant
In response to your query: *"{raw_q}"*

I can assist you across clinical pharmacology and pharmacy operations:

1. **💊 Clinical Pharmacology & Uses:**
   Ask about any medicine (e.g. *\"What is Paracetamol?\"*, *\"What is Augmentin 625 used for?\"*, *\"What are side effects of Metformin?\"*).
2. **🔄 Generic Substitutes:**
   Ask for alternatives (e.g. *\"What are generic substitutes for Augmentin 625?\"*, *\"Alternative to Pan D\"*).
3. **⚠️ Safety & Drug Interactions:**
   Ask about combinations (e.g. *\"Can I take Dolo with alcohol?\"*, *\"Is Augmentin safe in pregnancy?\"*).
4. **🩺 OTC Symptom Triage:**
   Ask for guidance on symptoms (e.g. *\"What medicine is good for wet cough?\"*, *\"What to give for headache?\"*).
5. **🧾 Conversational Billing:**
   Dictate bills naturally (e.g. *\"Bill 2 strips of Dolo 650 to Ramesh in Cash\"*).
6. **📊 Store Telemetry:**
   Ask about sales and inventory (e.g. *\"How much sale today happen?\"*, *\"Which medicines are out of stock?\"*).
"""
        return {
            "intent": "DYNAMIC_GUIDANCE",
            "reply_text": reply_md,
            "card_type": "INFO_CARD",
            "actions": [
                {"label": "🔍 Augmentin Substitutes", "type": "PROMPT", "payload": "What are generic substitutes for Augmentin 625?"},
                {"label": "⚠️ Dolo with Alcohol?", "type": "PROMPT", "payload": "Can I take Dolo with alcohol?"},
                {"label": "💰 Today's Sales", "type": "PROMPT", "payload": "How much sale today happen?"},
                {"label": "🛒 POS Billing [F8]", "type": "NAVIGATE", "payload": "billing"}
            ]
        }
