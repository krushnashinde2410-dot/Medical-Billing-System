# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing & POS System
JSON Data Import Tool: Imports Medicines, Batches, Customers, Bills, and Doctors from any JSON file.
Usage:
    python import_json_data.py [optional_path_to_json_file]
"""

import os
import sys
import json
import uuid
import shutil
from datetime import datetime, timezone

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DB_FILE = os.path.join(DATA_DIR, "medical_shop_store.json")
BACKUPS_DIR = os.path.join(os.path.dirname(__file__), "backups")

def get_iso_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def to_minor_units(val):
    if val is None:
        return "0"
    try:
        val_float = float(val)
        return str(int(round(val_float * 100.0)))
    except Exception:
        return "0"

def parse_money_float(val):
    if val is None:
        return 0.0
    val_str = str(val).strip()
    if not val_str:
        return 0.0
    try:
        if '.' in val_str:
            return float(val_str)
        return float(val_str) / 100.0
    except ValueError:
        return 0.0

def load_database():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[!] Warning: Could not read existing DB ({e}), creating fresh state.")
            data = {"sequences": {}, "tables": {}}
    else:
        data = {"sequences": {}, "tables": {}}

    data.setdefault("sequences", {})
    data.setdefault("tables", {})
    tables = data["tables"]
    for t in [
        "medicines", "medicine_batches", "sales", "customers",
        "doctors", "suppliers", "purchases", "returns",
        "users", "settings", "audit_logs", "inventory_transactions"
    ]:
        tables.setdefault(t, [])
    return data

def save_database(data):
    os.makedirs(BACKUPS_DIR, exist_ok=True)
    # Create safety backup first
    if os.path.exists(DB_FILE):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(BACKUPS_DIR, f"backup_before_import_{ts}.json")
        shutil.copy2(DB_FILE, backup_path)
        print(f"[+] Created safety backup at: {backup_path}")

    temp_path = DB_FILE + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(temp_path, DB_FILE)
    print(f"[+] Saved updated database to: {DB_FILE}")

def import_data(source_json_path):
    print("=" * 65)
    print(" Aarogyam Medical Billing — JSON Data Importer")
    print("=" * 65)
    print(f"[*] Reading source file: {source_json_path}")

    if not os.path.exists(source_json_path):
        print(f"[!] Error: File '{source_json_path}' not found.")
        sys.exit(1)

    with open(source_json_path, "r", encoding="utf-8") as f:
        input_data = json.load(f)

    db = load_database()
    tables = db["tables"]
    sequences = db["sequences"]
    now_iso = get_iso_now()

    # -------------------------------------------------------------
    # 1. Import Doctors
    # -------------------------------------------------------------
    doctors_input = input_data.get("doctors", [])
    doc_count = 0
    for d in doctors_input:
        name = d.get("name", "").strip()
        if not name:
            continue
        doc_id = d.get("doctorId") or d.get("id") or ""
        if not doc_id:
            seq = sequences.get("doctor_id", 0) + 1
            sequences["doctor_id"] = seq
            doc_id = f"DOC{seq:06d}"

        # Match existing doctor by ID or exact Name
        existing = next((x for x in tables["doctors"] if x.get("doctorId") == doc_id or x.get("name").lower() == name.lower()), None)
        record = {
            "_id": existing.get("_id") if existing else str(uuid.uuid4()),
            "doctorId": doc_id,
            "name": name,
            "specialization": d.get("specialization", "General Physician"),
            "qualification": d.get("qualification", "MBBS"),
            "clinicName": d.get("clinicName", ""),
            "clinicAddress": d.get("clinicAddress", ""),
            "phone": d.get("phone", ""),
            "email": d.get("email", ""),
            "registrationNumber": d.get("registrationNumber", ""),
            "notes": d.get("notes", ""),
            "status": d.get("status", "ACTIVE"),
            "createdAt": existing.get("createdAt") if existing else now_iso,
            "updatedAt": now_iso
        }
        if existing:
            existing.update(record)
        else:
            tables["doctors"].append(record)
        doc_count += 1
    print(f"[OK] Processed {doc_count} Doctor record(s).")

    # -------------------------------------------------------------
    # 2. Import Medicines
    # -------------------------------------------------------------
    medicines_input = input_data.get("medicines", [])
    med_count = 0
    med_id_map = {} # Map original medicineId to resolved medicineId

    for m in medicines_input:
        name = m.get("name", "").strip()
        if not name:
            continue
        med_id = m.get("medicineId") or m.get("id") or ""
        if not med_id:
            seq = sequences.get("medicines", 0) + 1
            sequences["medicines"] = seq
            med_id = f"MED{seq:06d}"

        existing = next((x for x in tables["medicines"] if x.get("medicineId") == med_id or x.get("name").lower() == name.lower()), None)
        record = {
            "_id": existing.get("_id") if existing else str(uuid.uuid4()),
            "medicineId": existing.get("medicineId") if existing else med_id,
            "name": name,
            "genericName": m.get("genericName", ""),
            "brandName": m.get("brandName", ""),
            "category": m.get("category", "Tablet"),
            "manufacturer": m.get("manufacturer", ""),
            "barcode": str(m.get("barcode", "")),
            "hsnCode": str(m.get("hsnCode", "3004")),
            "packSize": m.get("packSize", "10s"),
            "unit": m.get("unit", "Strip"),
            "gstRate": f"{float(m.get('gstRate', 12.0)):.2f}",
            "minimumStock": str(m.get("minimumStock", 10)),
            "maximumStock": str(m.get("maximumStock", 500)),
            "prescriptionRequired": "true" if str(m.get("prescriptionRequired")).lower() in ["true", "1"] else "false",
            "scheduleCategory": m.get("scheduleCategory", "OTC"),
            "storageLocation": m.get("storageLocation", ""),
            "status": m.get("status", "ACTIVE"),
            "createdAt": existing.get("createdAt") if existing else now_iso,
            "updatedAt": now_iso
        }
        resolved_med_id = record["medicineId"]
        med_id_map[med_id] = resolved_med_id
        med_id_map[name.lower()] = resolved_med_id

        if existing:
            existing.update(record)
        else:
            tables["medicines"].append(record)
        med_count += 1
    print(f"[OK] Processed {med_count} Medicine record(s).")

    # -------------------------------------------------------------
    # 3. Import Medicine Batches
    # -------------------------------------------------------------
    batches_input = input_data.get("batches") or input_data.get("medicine_batches") or []
    batch_count = 0
    for b in batches_input:
        med_ref = b.get("medicineId", "")
        resolved_med_id = med_id_map.get(med_ref, med_ref)
        batch_no = b.get("batchNumber", "").strip()
        if not resolved_med_id or not batch_no:
            continue

        existing = next((x for x in tables["medicine_batches"] if x.get("medicineId") == resolved_med_id and x.get("batchNumber") == batch_no), None)
        
        mrp_val = b.get("mrp")
        sell_val = b.get("sellingPrice")
        cost_val = b.get("purchasePrice") or b.get("costPrice")
        
        mrp_minor = to_minor_units(mrp_val) if '.' in str(mrp_val) else str(int(mrp_val or 0))
        sell_minor = to_minor_units(sell_val) if '.' in str(sell_val) else str(int(sell_val or 0))
        cost_minor = to_minor_units(cost_val) if '.' in str(cost_val) else str(int(cost_val or 0))

        record = {
            "_id": existing.get("_id") if existing else str(uuid.uuid4()),
            "medicineId": resolved_med_id,
            "batchNumber": batch_no,
            "barcode": str(b.get("barcode", "")),
            "expiryDate": b.get("expiryDate", "2028-12-31T00:00:00Z"),
            "manufacturingDate": b.get("manufacturingDate", "2026-01-01T00:00:00Z"),
            "purchasePrice": cost_minor,
            "mrp": mrp_minor,
            "sellingPrice": sell_minor,
            "quantity": str(b.get("quantity", 0)),
            "initialQuantity": str(b.get("initialQuantity", b.get("quantity", 0))),
            "supplierId": b.get("supplierId", "SUP000001"),
            "purchaseInvoiceNumber": b.get("purchaseInvoiceNumber", ""),
            "status": b.get("status", "ACTIVE"),
            "createdAt": existing.get("createdAt") if existing else now_iso,
            "updatedAt": now_iso
        }
        if existing:
            existing.update(record)
        else:
            tables["medicine_batches"].append(record)
        batch_count += 1
    print(f"[OK] Processed {batch_count} Medicine Batch record(s).")

    # -------------------------------------------------------------
    # 4. Import Customers
    # -------------------------------------------------------------
    customers_input = input_data.get("customers", [])
    cust_count = 0
    cust_id_map = {}

    for c in customers_input:
        name = c.get("name", "").strip()
        if not name:
            continue
        cust_id = c.get("customerId") or c.get("id") or ""
        if not cust_id:
            seq = sequences.get("customer_id", 0) + 1
            sequences["customer_id"] = seq
            cust_id = f"CUST{seq:06d}"

        # Check existing by ID or phone number
        phone = str(c.get("mobile") or c.get("phone") or "")
        existing = next((x for x in tables["customers"] if x.get("customerId") == cust_id or (phone and x.get("mobile") == phone)), None)

        credit_limit_val = c.get("creditLimit", 5000.0)
        out_bal_val = c.get("outstandingBalance", 0.0)
        tot_pur_val = c.get("totalPurchases", 0.0)

        record = {
            "_id": existing.get("_id") if existing else str(uuid.uuid4()),
            "customerId": existing.get("customerId") if existing else cust_id,
            "name": name,
            "mobile": phone,
            "email": c.get("email", ""),
            "address": c.get("address", ""),
            "doctorName": c.get("doctorName", ""),
            "gstin": c.get("gstin", ""),
            "dateOfBirth": c.get("dateOfBirth", ""),
            "creditLimit": to_minor_units(credit_limit_val) if '.' in str(credit_limit_val) else str(int(credit_limit_val or 500000)),
            "outstandingBalance": to_minor_units(out_bal_val) if '.' in str(out_bal_val) else str(int(out_bal_val or 0)),
            "totalPurchases": to_minor_units(tot_pur_val) if '.' in str(tot_pur_val) else str(int(tot_pur_val or 0)),
            "notes": c.get("notes", ""),
            "status": c.get("status", "ACTIVE"),
            "createdAt": existing.get("createdAt") if existing else now_iso,
            "updatedAt": now_iso
        }
        resolved_cust_id = record["customerId"]
        cust_id_map[cust_id] = resolved_cust_id
        cust_id_map[name.lower()] = resolved_cust_id

        if existing:
            existing.update(record)
        else:
            tables["customers"].append(record)
        cust_count += 1
    print(f"[OK] Processed {cust_count} Customer record(s).")

    # -------------------------------------------------------------
    # 5. Import Bills / Sales
    # -------------------------------------------------------------
    bills_input = input_data.get("bills") or input_data.get("sales") or []
    bill_count = 0

    for s in bills_input:
        inv_no = s.get("invoiceNumber", "").strip()
        if not inv_no:
            seq = sequences.get("invoice_number", 0) + 1
            sequences["invoice_number"] = seq
            inv_no = f"INV-2026-{seq:06d}"

        existing = next((x for x in tables["sales"] if x.get("invoiceNumber") == inv_no), None)

        sale_items = s.get("items", [])
        serialized_items = []
        parsed_items_for_obj = []

        subtotal = float(s.get("subtotal") or 0.0)
        grand_total = float(s.get("grandTotal") or subtotal)
        total_tax = float(s.get("totalTax") or 0.0)
        cgst_amt = float(s.get("cgstAmount") or (total_tax / 2.0))
        sgst_amt = float(s.get("sgstAmount") or (total_tax / 2.0))
        igst_amt = float(s.get("igstAmount") or 0.0)
        taxable_amt = float(s.get("taxableAmount") or (grand_total - total_tax))
        total_disc = float(s.get("totalDiscount") or s.get("discountAmount") or 0.0)
        round_off = float(s.get("roundOff") or 0.0)
        paid_amt = float(s.get("paidAmount") or grand_total)
        change_ret = float(s.get("changeReturned") or 0.0)

        for item in sale_items:
            med_id = item.get("medicineId", "")
            med_name = item.get("medicineName", "")
            gen_name = item.get("genericName", "")
            batch_no = item.get("batchNumber", "")
            batch_id = item.get("batchId", "")
            exp_date = item.get("expiryDate", "")
            qty = int(item.get("quantity") or 1)
            mrp_val = float(item.get("mrp") or 0.0)
            price_val = float(item.get("unitPrice") or item.get("sellingPrice") or mrp_val)
            disc_pct = float(item.get("discountPercent") or 0.0)
            disc_amt = float(item.get("discountAmount") or 0.0)
            gst_rate = float(item.get("gstRate") or 12.0)
            item_total = float(item.get("totalAmount") or (qty * price_val))

            serialized_items.append(
                f"{med_id}^{med_name}^{gen_name}^{batch_no}^{batch_id}^{exp_date}^^^"
                f"{qty}^{to_minor_units(mrp_val)}^{to_minor_units(price_val)}^{disc_pct:.2f}^{to_minor_units(disc_amt)}^"
                f"{gst_rate:.2f}^{to_minor_units(cgst_amt)}^{to_minor_units(sgst_amt)}^{to_minor_units(igst_amt)}^{to_minor_units(item_total)}"
            )

        cust_name = s.get("customerName", "Walk-in Customer")
        cust_id = cust_id_map.get(s.get("customerId", ""), s.get("customerId", ""))
        doc_name = s.get("doctorName", "")
        pay_mode = s.get("paymentMode", "CASH")
        sale_date = s.get("saleDate") or now_iso

        record = {
            "_id": existing.get("_id") if existing else str(uuid.uuid4()),
            "invoiceNumber": inv_no,
            "saleDate": sale_date,
            "customerId": cust_id,
            "customerName": cust_name,
            "customerPhone": s.get("customerPhone", ""),
            "patientName": cust_name,
            "doctorName": doc_name,
            "paymentMode": pay_mode,
            "subtotal": to_minor_units(subtotal),
            "itemDiscountTotal": to_minor_units(total_disc),
            "billDiscountPercent": f"{float(s.get('discountPercent', 0.0)):.6f}",
            "billDiscountAmount": to_minor_units(total_disc),
            "totalDiscount": to_minor_units(total_disc),
            "taxableAmount": to_minor_units(taxable_amt),
            "cgstAmount": to_minor_units(cgst_amt),
            "sgstAmount": to_minor_units(sgst_amt),
            "igstAmount": to_minor_units(igst_amt),
            "totalTax": to_minor_units(total_tax),
            "roundOff": to_minor_units(round_off),
            "grandTotal": to_minor_units(grand_total),
            "paidAmount": to_minor_units(paid_amt),
            "changeReturned": to_minor_units(change_ret),
            "cashierId": "admin",
            "cashierName": s.get("cashierName", "Admin"),
            "itemsSerialized": "||".join(serialized_items),
            "notes": s.get("notes", f"Prescribed by: {doc_name}" if doc_name else ""),
            "status": s.get("status", "COMPLETED"),
            "createdAt": existing.get("createdAt") if existing else sale_date,
            "updatedAt": now_iso
        }

        # Also store items clean array for rich inspection
        record["items"] = sale_items

        if existing:
            existing.update(record)
        else:
            tables["sales"].append(record)

        # Update customer purchases if matched
        if cust_id:
            for c_rec in tables["customers"]:
                if c_rec.get("customerId") == cust_id:
                    curr_tot = parse_money_float(c_rec.get("totalPurchases"))
                    c_rec["totalPurchases"] = to_minor_units(curr_tot + grand_total)
                    if pay_mode == "CREDIT":
                        curr_bal = parse_money_float(c_rec.get("outstandingBalance"))
                        c_rec["outstandingBalance"] = to_minor_units(curr_bal + (grand_total - paid_amt))
                    break

        bill_count += 1
    print(f"[OK] Processed {bill_count} Sales/Bill invoice(s).")

    # Save to database
    save_database(db)

    print("\n" + "=" * 65)
    print(" SUMMARY OF IMPORTED DATA:")
    print("=" * 65)
    print(f" • Doctors in Registry:    {len(tables['doctors'])}")
    print(f" • Total Medicines:        {len(tables['medicines'])}")
    print(f" • Total Medicine Batches: {len(tables['medicine_batches'])}")
    print(f" • Total Customers:        {len(tables['customers'])}")
    print(f" • Total Sales Invoices:   {len(tables['sales'])}")
    
    total_revenue = sum(parse_money_float(s.get("grandTotal")) for s in tables["sales"])
    print(f" • Total Billed Turnover:  Rs. {total_revenue:,.2f}")
    print("=" * 65)
    print("[SUCCESS] All data imported and linked successfully!")

if __name__ == "__main__":
    file_arg = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "sample_medical_data.json")
    import_data(file_arg)
