from datetime import datetime, timedelta, timezone

import pytest
from app import models_db


@pytest.mark.parametrize('offset,minutes,expected', [(30, 60, 409), (-30, 60, 409),
    (0, 60, 409), (-30, 180, 409), (90, 60, 200), (-60, 60, 200)])
def test_booking_overlap(client, auth_headers_factory, mentor_factory, offset, minutes, expected):
    _, headers = auth_headers_factory()
    _, mentor = mentor_factory()
    start = datetime.now(timezone.utc) + timedelta(days=3)
    payload = {'mentor_id': mentor.id, 'session_date': start.isoformat(), 'duration_minutes': 90}
    first = client.post('/api/v1/bookings', headers=headers, json=payload)
    assert first.status_code == 200
    payload.update(session_date=(start + timedelta(minutes=offset)).isoformat(), duration_minutes=minutes)
    result = client.post('/api/v1/bookings', headers=headers, json=payload)
    assert result.status_code == expected, result.text
    if expected == 409:
        assert 'Выберите другой интервал' in result.json()['detail']


def test_completed_booking_cannot_be_cancelled(client, auth_headers_factory, mentor_factory, db_session):
    _, headers = auth_headers_factory()
    _, mentor = mentor_factory()
    response = client.post('/api/v1/bookings', headers=headers, json={
        'mentor_id': mentor.id, 'session_date': (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
        'duration_minutes': 60,
    })
    booking = db_session.get(models_db.Booking, response.json()['id'])
    booking.status = 'completed'
    db_session.commit()
    result = client.put(f'/api/v1/bookings/{booking.id}/cancel', headers=headers)
    assert result.status_code == 400, result.text
    db_session.refresh(booking)
    assert booking.status == 'completed'


def test_concurrent_requests_keep_one_booking(testing_session_local, user_factory, mentor_factory, db_session, test_engine):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from fastapi import HTTPException
    from sqlalchemy import select, func
    from app import schemas
    from app.services.booking_service import BookingService
    user = user_factory()
    _, mentor = mentor_factory()
    user_id, mentor_id = user.id, mentor.id
    db_session.close()
    from app.database import configure_sqlite_transactions
    test_engine.dispose()
    configure_sqlite_transactions(test_engine)
    gate = Barrier(2)
    start = datetime.now(timezone.utc) + timedelta(days=4)

    def book():
        with testing_session_local() as db:
            gate.wait(timeout=5)
            try:
                BookingService.create_booking(db, user_id, schemas.BookingCreate(
                    mentor_id=mentor_id, session_date=start, duration_minutes=60))
                return 200
            except HTTPException as error:
                return error.status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: book(), range(2)))
    assert sorted(results) == [200, 409]
    with testing_session_local() as db:
        assert db.scalar(select(func.count()).select_from(models_db.Booking)) == 1


def test_extension_conflict_preserves_booking_and_cancel_frees_slot(client, auth_headers_factory, mentor_factory):
    _, headers = auth_headers_factory()
    _, mentor = mentor_factory()
    start = datetime.now(timezone.utc) + timedelta(days=6)
    def create(offset):
        return client.post('/api/v1/bookings', headers=headers, json={
            'mentor_id': mentor.id, 'session_date': (start + timedelta(minutes=offset)).isoformat(),
            'duration_minutes': 60,
        })
    first, second = create(0), create(90)
    assert first.status_code == second.status_code == 200
    path = f"/api/v1/bookings/{first.json()['id']}"
    assert client.put(path, headers=headers, json={'duration_minutes': 120}).status_code == 409
    assert client.get(path, headers=headers).json()['duration_minutes'] == 60
    assert client.put(path + '/cancel', headers=headers).json()['status'] == 'cancelled'
    assert create(0).status_code == 200


def test_cancel_owner_foreign_repeat_and_history(client, auth_headers_factory, mentor_factory):
    _, owner = auth_headers_factory()
    _, other = auth_headers_factory()
    _, mentor = mentor_factory()
    created = client.post('/api/v1/bookings', headers=owner, json={
        'mentor_id': mentor.id, 'session_date': (datetime.now(timezone.utc) + timedelta(days=9)).isoformat(),
        'duration_minutes': 60,
    })
    path = f"/api/v1/bookings/{created.json()['id']}"
    assert client.put(path + '/cancel', headers=other).status_code == 403
    assert client.get(path, headers=owner).json()['status'] == 'active'
    assert client.put(path + '/cancel', headers=owner).status_code == 200
    assert client.put(path + '/cancel', headers=owner).status_code == 400
    assert client.get(path, headers=owner).json()['status'] == 'cancelled'


def test_move_conflict_and_different_mentors(client, auth_headers_factory, mentor_factory):
    _, headers = auth_headers_factory()
    _, mentor = mentor_factory()
    _, other_mentor = mentor_factory()
    start = datetime.now(timezone.utc) + timedelta(days=10)
    def create(mentor_id, offset):
        result = client.post('/api/v1/bookings', headers=headers, json={
            'mentor_id': mentor_id, 'session_date': (start + timedelta(minutes=offset)).isoformat(),
            'duration_minutes': 60,
        })
        assert result.status_code == 200
        return result.json()
    first = create(mentor.id, 0)
    second = create(mentor.id, 120)
    create(other_mentor.id, 0)
    path = f"/api/v1/bookings/{second['id']}"
    assert client.put(path, headers=headers, json={'session_date': (start+timedelta(minutes=30)).isoformat()}).status_code == 409
    assert client.get(path, headers=headers).json()['session_date'] == second['session_date']
    assert client.put(f"/api/v1/bookings/{first['id']}", headers=headers, json={'notes': 'unchanged interval'}).status_code == 200


def test_concurrent_http_requests(client, auth_headers_factory, mentor_factory, db_session, test_engine):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from app.database import configure_sqlite_transactions
    from sqlalchemy import select, func
    _, headers = auth_headers_factory()
    _, mentor = mentor_factory()
    payload = {'mentor_id': mentor.id,
               'session_date': (datetime.now(timezone.utc)+timedelta(days=11)).isoformat(),
               'duration_minutes': 90}
    db_session.close()
    test_engine.dispose()
    configure_sqlite_transactions(test_engine)
    gate = Barrier(2)
    def book(_):
        gate.wait(timeout=5)
        return client.post('/api/v1/bookings', headers=headers, json=payload).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(book, range(2))) == [200, 409]
    with test_engine.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(models_db.Booking)) == 1
