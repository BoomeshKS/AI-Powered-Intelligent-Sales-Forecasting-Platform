"""Versioned, additive upgrades for the original milestone databases."""
from sqlalchemy import inspect, select, text
from backend import accounts, ledger, models
from backend.database import Base


def upgrade(engine):
    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(7642104)"))
        else:
            conn.exec_driver_sql("BEGIN IMMEDIATE")
        conn.execute(text("CREATE TABLE IF NOT EXISTS schema_versions (version INTEGER PRIMARY KEY)"))
        version=conn.scalar(text("SELECT MAX(version) FROM schema_versions"))
        if version and version>2:
            raise RuntimeError("Database schema is newer than this application.")
        if version==2:
            return
        if version==1:
            conn.execute(text("ALTER TABLE leads ADD COLUMN first_won_on DATE"))
            conn.execute(text("UPDATE leads SET first_won_on=outcome_date WHERE lead_status='Closed Won'"))
            conn.execute(text("INSERT INTO schema_versions (version) VALUES (2)"))
            return
        legacy = set(inspect(conn).get_table_names()) & {t.name for t in Base.metadata.tables.values()}
        Base.metadata.create_all(conn)
        owner = None
        for table in Base.metadata.sorted_tables:
            if table.name not in legacy:
                continue
            existing = {col["name"] for col in inspect(conn).get_columns(table.name)}
            for col in table.columns:
                if col.name in existing:
                    continue
                sql_type = col.type.compile(dialect=conn.dialect)
                ref = " REFERENCES users(id)" if col.name == "owner_id" else ""
                conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {sql_type}{ref}'))
            if "owner_id" in table.c:
                unowned = conn.execute(select(table.c.owner_id).where(table.c.owner_id.is_(None)).limit(1)).first()
                if unowned:
                    if owner is None:
                        owner = conn.execute(accounts.User.__table__.insert().values(
                            email="legacy@invalid.local", name="Legacy records", password_hash="disabled",
                            active=False, workspace="legacy", role="manager"
                        )).inserted_primary_key[0]
                    conn.execute(table.update().where(table.c.owner_id.is_(None)).values(owner_id=owner))
            for index in table.indexes:
                index.create(conn, checkfirst=True)
        if "leads" in legacy:
            conn.execute(text("UPDATE leads SET source='Direct' WHERE source IS NULL"))
            conn.execute(text("UPDATE leads SET lead_status='New' WHERE lead_status IS NULL"))
            conn.execute(text("UPDATE leads SET tech_stack='[]' WHERE tech_stack IS NULL"))
            conn.execute(text("UPDATE leads SET created_at=CURRENT_TIMESTAMP WHERE created_at IS NULL"))
        if "lead_scores" in legacy:
            conn.execute(text("UPDATE lead_scores SET conversion_probability=conversion_probability/100.0"))
        if "crm_contact_mappings" in legacy:
            conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS uq_mapping_identity ON crm_contact_mappings(owner_id, crm_platform, external_id)"))
        conn.execute(text("INSERT INTO schema_versions (version) VALUES (1),(2)"))


if __name__ == "__main__":
    from backend.database import engine
    upgrade(engine)
    print("Schema version 2 is ready.")
