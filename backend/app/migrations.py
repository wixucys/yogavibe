"""Versioned, transactional SQLite migrations; python -m app.migrations --help."""
import argparse
from pathlib import Path
import sqlite3

from sqlalchemy import inspect

from .database import engine

LATEST = 2
BASELINE = Path(__file__).with_name('migration_sql') / '001_baseline.sql'
INDEX = 'ix_bookings_mentor_status_date'


def _baseline_schema():
    with sqlite3.connect(':memory:') as db:
        db.executescript(BASELINE.read_text())
        names = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {name: {row[1]: (row[2], row[3], row[5]) for row in db.execute(f'PRAGMA table_info("{name}")')} for name in names}


def migrate(target_engine=engine, target=LATEST):
    if target_engine.dialect.name != 'sqlite':
        raise RuntimeError('These migrations support SQLite only')
    if target not in (1, 2):
        raise ValueError('Supported revisions: 1, 2; revision 0 requires restoring a backup')
    with target_engine.begin() as conn:
        inspector = inspect(conn)
        tables = set(inspector.get_table_names())
        versioned = 'schema_revision' in tables
        current = conn.exec_driver_sql('SELECT version FROM schema_revision WHERE id=1').scalar() if versioned else 0
        if current is None or current not in (0, 1, 2):
            raise RuntimeError('Unknown database revision; refusing to alter the database')
        if current == 0:
            schema = _baseline_schema()
            existing = tables - {'schema_revision'}
            if existing:
                # Adopt only a complete known legacy schema. Never silently mark
                # an incompatible database as migrated.
                if existing != set(schema) or any(
                    {row[1]: (row[2], row[3], row[5]) for row in conn.exec_driver_sql(f'PRAGMA table_info("{t}")')} != columns
                    for t, columns in schema.items()
                ):
                    raise RuntimeError('Legacy schema differs from revision 1; restore or write an explicit migration')
            else:
                for statement in BASELINE.read_text().split(';'):
                    if statement.strip():
                        conn.exec_driver_sql(statement)
            conn.exec_driver_sql('CREATE TABLE IF NOT EXISTS schema_revision (id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL)')
            conn.exec_driver_sql('INSERT INTO schema_revision(id, version) VALUES (1, 1)')
            current = 1
        if current == 1 and target == 2:
            conn.exec_driver_sql(f'CREATE INDEX {INDEX} ON bookings (mentor_id, status, session_date)')
        elif current == 2 and target == 1:
            conn.exec_driver_sql(f'DROP INDEX {INDEX}')
        conn.exec_driver_sql('UPDATE schema_revision SET version=? WHERE id=1', (target,))
    return target


def revision(target_engine=engine):
    with target_engine.connect() as conn:
        if 'schema_revision' not in inspect(conn).get_table_names():
            return 0
        return conn.exec_driver_sql('SELECT version FROM schema_revision WHERE id=1').scalar()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['upgrade', 'downgrade', 'status'])
    parser.add_argument('--target', type=int, default=LATEST)
    args = parser.parse_args()
    print(revision() if args.action == 'status' else migrate(target=args.target))
