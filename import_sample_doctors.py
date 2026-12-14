#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Aarogyam Medical Billing ERP - CLI Doctor Import & Export Utility
Usage:
    python import_sample_doctors.py                      # imports sample_doctors.json
    python import_sample_doctors.py custom_doctors.json # imports specified file
    python import_sample_doctors.py --export             # exports doctors to doctors_export.json
"""

import sys
import os
import json
import argparse

# Ensure project root is on sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from python_app.core.database import JSONDatabase
from python_app.core.doctor_import_export import import_sample_doctors, export_doctors_to_json

def main():
    parser = argparse.ArgumentParser(description="Import/Export Doctor records into Aarogyam Medical Billing ERP")
    parser.add_argument("file", nargs="?", default="sample_doctors.json", help="Path to JSON file to import (default: sample_doctors.json)")
    parser.add_argument("-f", "--file", dest="file_opt", default=None, help="Path to JSON file to import (alias)")
    parser.add_argument("--export", action="store_true", help="Export existing doctors to JSON instead of importing")
    parser.add_argument("--output", default="doctors_export.json", help="Output file path when exporting (default: doctors_export.json)")
    parser.add_argument("--enforce-ten", action="store_true", help="Enforce that the file contains exactly 10 records")

    args = parser.parse_args()

    db = JSONDatabase()

    if args.export:
        print("=" * 65)
        print("   🏥  AAROGYAM MEDICAL BILLING ERP - DOCTOR EXPORT")
        print("=" * 65)
        data = export_doctors_to_json(db)
        out_path = os.path.abspath(args.output)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"✅ Successfully exported {data['count']} doctor records to:\n   {out_path}")
        print("=" * 65)
        return

    # Import mode
    target_file = args.file_opt or args.file
    file_path = os.path.abspath(target_file)
    print("=" * 65)
    print("   🏥  AAROGYAM MEDICAL BILLING ERP - DOCTOR IMPORT")
    print("=" * 65)
    print(f"   📂 Source File: {file_path}")

    if not os.path.exists(file_path):
        print(f"❌ Error: File not found: {file_path}")
        sys.exit(1)

    summary = import_sample_doctors(file_path, db=db, enforce_exact_ten=args.enforce_ten)

    print("-" * 65)
    print(f"   📊 Total Records in JSON:      {summary['total_records']}")
    print(f"   ✅ Successfully Imported:      {summary['imported_count']}")
    print(f"   ⚠️  Already Existing / Skipped: {summary['skipped_count']}")
    print(f"   ❌ Failed Records:             {summary['failed_count']}")
    print(f"   🕒 Import Timestamp:           {summary['import_timestamp']}")
    print("-" * 65)

    if summary['imported_doctors']:
        print("\n✨ Imported Doctors:")
        for doc in summary['imported_doctors']:
            print(f"   • [{doc['doctor_id']}] {doc['name']} - {doc['specialization']} (OPD: ₹{doc['fee']})")

    if summary['skipped_doctors']:
        print("\n⏩ Skipped Doctors (Duplicates Protected):")
        for s in summary['skipped_doctors']:
            print(f"   • [{s['doctor_id']}] {s['name']}: {s['reason']}")

    if summary['errors']:
        print("\n❌ Errors Encountered:")
        for err in summary['errors']:
            print(f"   • {err}")

    print("\n" + "=" * 65)

if __name__ == "__main__":
    main()
