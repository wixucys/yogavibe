from sqlalchemy import create_engine, inspect
import pytest
from app.database import configure_sqlite_transactions
from app.migrations import migrate, revision, INDEX


def test_legacy_upgrade_and_rollback_preserve_users_and_bookings(db_session, test_engine, user_factory, mentor_factory):
    from app import crud, schemas
    from datetime import datetime, timedelta, timezone
    user = user_factory()
    _, mentor = mentor_factory()
    booking = crud.booking_crud.create_booking(db_session, schemas.BookingCreate(
        mentor_id=mentor.id, session_date=datetime.now(timezone.utc) + timedelta(days=8),
        duration_minutes=60), user.id)
    identity = user.id, user.hashed_password, booking.id, booking.price
    db_session.close()
    test_engine.dispose()
    configure_sqlite_transactions(test_engine)
    assert revision(test_engine) == 0
    for target in (2, 2, 1, 2):
        assert migrate(test_engine, target) == target
        with test_engine.connect() as conn:
            assert conn.exec_driver_sql('SELECT hashed_password FROM users WHERE id=?', (identity[0],)).scalar() == identity[1]
            assert conn.exec_driver_sql('SELECT price FROM bookings WHERE id=?', (identity[2],)).scalar() == identity[3]
            assert (INDEX in {i['name'] for i in inspect(conn).get_indexes('bookings')}) == (target == 2)


def test_empty_database_migrates_and_unknown_schema_is_rejected(tmp_path):
    engine = create_engine('sqlite:///' + str(tmp_path / 'new.db'))
    configure_sqlite_transactions(engine)
    assert migrate(engine) == 2
    assert revision(engine) == 2
    with engine.begin() as conn:
        conn.exec_driver_sql('UPDATE schema_revision SET version=999')
    with pytest.raises(RuntimeError, match='Unknown'):
        migrate(engine)
    assert revision(engine) == 999
    engine.dispose()
    broken = create_engine('sqlite:///' + str(tmp_path / 'broken.db'))
    configure_sqlite_transactions(broken)
    with broken.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE users (id INTEGER PRIMARY KEY)')
    with pytest.raises(RuntimeError, match='Legacy schema'):
        migrate(broken)
    assert revision(broken) == 0
    assert inspect(broken).get_table_names() == ['users']
