# MongoDB to PostgreSQL migration

The production application now uses PostgreSQL through `DATABASE_URL`. The
existing JSON-shaped domain interface is preserved, and isolated tests can
continue to pass `data_dir` to use JSON fixtures.

## One-time data migration

1. Create a PostgreSQL database and keep MongoDB Atlas unchanged.
2. Install project dependencies: `pip install -r requirements.txt`.
3. Set `MONGODB_URI`, `MONGODB_DATABASE` (if non-default), and
   `DATABASE_URL` in your local shell. Use the PostgreSQL EXTERNAL URL for
   this local migration, with TLS enabled (`sslmode=require`).
4. Run `python scripts/migrate_mongodb_to_postgresql.py`.
5. Compare the reported row count and table count with MongoDB. Do not use
   `--replace` unless you intentionally want to clear existing PostgreSQL
   application rows before importing.
6. Configure the Render web service's `DATABASE_URL` to the PostgreSQL
   INTERNAL URL. Do not set MongoDB credentials on the deployed service.
7. Deploy and verify login, medicines, customers, doctors, billing, purchases,
   returns, settings, users/roles, and audit history before retiring MongoDB.

The app stores each logical application table as ordered JSONB rows in
`app_data_rows`, plus sequence/table metadata in `app_meta`. This minimizes
risk to the existing business logic while moving persistence to PostgreSQL.
It is an application-compatibility migration, not a normalized relational
schema redesign; normalized foreign-key tables can be introduced separately
with dedicated data migrations.
