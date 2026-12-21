#!/usr/bin/env python3
"""One-time, repeatable-safe migration from the application's MongoDB layout to PostgreSQL.

Required environment variables:
  MONGODB_URI
  DATABASE_URL
Optional:
  MONGODB_DATABASE (defaults to aarogyam_medical_billing)
  --replace (explicitly clear destination app_data_rows/app_meta before import)

Run from the repository root after installing requirements:
  python scripts/migrate_mongodb_to_postgresql.py

Use Render's EXTERNAL PostgreSQL URL for this local migration utility and append
?sslmode=require if it is not already present. The deployed app should use the
Render INTERNAL URL in DATABASE_URL.
"""
import argparse
import os
from datetime import date, datetime
from decimal import Decimal
from bson import ObjectId, Decimal128, Binary
from pymongo import MongoClient
import psycopg
from psycopg.types.json import Jsonb


def json_compatible(value):
    if isinstance(value, dict):
        return {str(key): json_compatible(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_compatible(item) for item in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, Decimal128):
        return str(value.to_decimal())
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, Binary):
        return value.hex()
    if isinstance(value, bytes):
        return value.hex()
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--replace",
        action="store_true",
        help="replace existing application rows in PostgreSQL (destructive to destination data)",
    )
    args = parser.parse_args()

    mongo_uri = os.environ.get("MONGODB_URI", "").strip()
    database_url = os.environ.get("DATABASE_URL", "").strip()
    if not mongo_uri or not database_url:
        raise SystemExit("Set MONGODB_URI and DATABASE_URL as environment variables; never put credentials in source code.")

    database_name = os.environ.get("MONGODB_DATABASE", "aarogyam_medical_billing").strip()
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=15000, connectTimeoutMS=15000)
    client.admin.command("ping")
    mongo_db = client[database_name]

    source_meta = mongo_db["_app_meta"].find_one({"_id": "sequences"}) or {}
    source_tables = {name: [] for name in (source_meta.get("tables", []) or [])}
    for collection_name in mongo_db.list_collection_names():
        if not collection_name.startswith("app_table_"):
            continue
        table_name = collection_name[len("app_table_"):]
        source_tables[table_name] = [
            json_compatible(document.get("payload", {}))
            for document in mongo_db[collection_name].find({}, {"payload": 1})
        ]

    total_rows = sum(len(rows) for rows in source_tables.values())
    print(f"Read {len(source_tables)} tables and {total_rows} records from MongoDB.")

    with psycopg.connect(database_url, connect_timeout=15, application_name="AarogyamMongoMigration") as pg:
        with pg.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_data_rows (
                    table_name TEXT NOT NULL,
                    row_index INTEGER NOT NULL,
                    payload JSONB NOT NULL,
                    PRIMARY KEY (table_name, row_index)
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_meta (
                    meta_key TEXT PRIMARY KEY,
                    payload JSONB NOT NULL
                )
            """)
            cursor.execute("SELECT COUNT(*) FROM app_data_rows")
            existing_rows = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM app_meta")
            existing_meta = cursor.fetchone()[0]
            if (existing_rows or existing_meta) and not args.replace:
                raise SystemExit(
                    f"Destination is not empty ({existing_rows} data rows, {existing_meta} metadata rows). "
                    "Review it first; rerun with --replace only if replacing destination data is intended."
                )
            if args.replace:
                cursor.execute("DELETE FROM app_data_rows")
                cursor.execute("DELETE FROM app_meta")

            for table_name, rows in source_tables.items():
                for row_index, payload in enumerate(rows):
                    cursor.execute(
                        "INSERT INTO app_data_rows (table_name, row_index, payload) VALUES (%s, %s, %s)",
                        (table_name, row_index, Jsonb(payload)),
                    )
            cursor.execute(
                "INSERT INTO app_meta (meta_key, payload) VALUES (%s, %s)",
                ("sequences", Jsonb({
                    "values": source_meta.get("values", {}) or {},
                    "tables": list(source_tables.keys()),
                })),
            )
            cursor.execute("SELECT COUNT(*) FROM app_data_rows")
            imported_rows = cursor.fetchone()[0]

    if imported_rows != total_rows:
        raise SystemExit(f"Verification failed: expected {total_rows} records, found {imported_rows}.")
    print(f"Verified {imported_rows} PostgreSQL records across {len(source_tables)} tables.")
    print("Migration finished. Keep MongoDB unchanged until the PostgreSQL app is verified.")
    client.close()


if __name__ == "__main__":
    main()
