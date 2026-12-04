from datetime import datetime, timedelta, timezone


def test_profile_and_mentor_card(client, auth_headers_factory, mentor_factory):
    _, headers = auth_headers_factory()
    _, mentor = mentor_factory()
    fields = dict(city='Москва', yoga_style='Хатха', experience='Начинающий', goals='Гибкость')
    assert client.put('/api/v1/users/me', headers=headers, json={**fields, 'role': 'admin'}).status_code == 200
    saved = client.get('/api/v1/users/me', headers=headers).json()
    assert all(saved[key] == value for key, value in fields.items())
    assert saved['role'] == 'user'
    card = client.get(f'/api/v1/mentors/{mentor.id}', headers=headers)
    assert card.status_code == 200
    assert card.json()['price'] == mentor.price
    assert client.get('/api/v1/mentors/999999', headers=headers).status_code == 404


def test_mentor_completion_and_user_cancellation(client, auth_headers_factory, mentor_factory):
    mentor_user, mentor = mentor_factory()
    from app.utils import create_access_token
    mentor_headers = {'Authorization': 'Bearer ' + create_access_token({'sub': str(mentor_user.id)})}
    _, headers = auth_headers_factory()
    created = client.post('/api/v1/bookings', headers=headers, json={
        'mentor_id': mentor.id, 'session_date': (datetime.now(timezone.utc) + timedelta(days=5)).isoformat(),
        'duration_minutes': 60,
    })
    assert created.status_code == 200
    booking_id = created.json()['id']
    completed = client.put(f'/api/v1/mentor/bookings/{booking_id}/complete', headers=mentor_headers)
    assert completed.status_code == 200, completed.text
    assert completed.json()['status'] == 'completed'
    assert client.put(f'/api/v1/bookings/{booking_id}/cancel', headers=headers).status_code == 400


def test_admin_guards_and_summary(client, auth_headers_factory):
    admin, headers = auth_headers_factory(role='admin')
    user, _ = auth_headers_factory()
    assert client.put(f'/api/v1/admin/users/{admin.id}', headers=headers, json={'is_active': False}).status_code == 400
    assert client.put(f'/api/v1/admin/users/{admin.id}/role', headers=headers, json={'role': 'user'}).status_code == 400
    result = client.put(f'/api/v1/admin/users/{user.id}', headers=headers, json={'is_active': False})
    assert result.status_code == 200
    summary = client.get('/api/v1/admin/dashboard', headers=headers)
    assert summary.status_code == 200
    assert summary.json()['total_users'] == 2
    assert summary.json()['active_users'] == 1
    assert summary.json()['admins_count'] == 1


def test_note_stale_editor_and_foreign_access(client, auth_headers_factory):
    _, owner = auth_headers_factory()
    _, other = auth_headers_factory()
    original = client.post('/api/v1/notes', headers=owner, json={'text': 'first'}).json()
    path = f"/api/v1/notes/{original['id']}"
    version = original.get('updated_at') or original['created_at']
    updated = client.put(path, headers=owner, json={'text': 'new', 'expected_updated_at': version})
    assert updated.status_code == 200, updated.text
    stale = client.put(path, headers=owner, json={'text': 'stale', 'expected_updated_at': version})
    assert stale.status_code == 409
    assert client.get(path, headers=owner).json()['text'] == 'new'
    assert client.get(path, headers=other).status_code == 403
