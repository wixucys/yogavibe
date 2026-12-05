"""Prepare/verify synthetic recovery data against the backend inside its container."""
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import sys
from urllib.parse import urlparse
from urllib.request import Request, urlopen

BASE = 'http://localhost:8000'
PNG = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII='

def request(path, data=None, token=None, method=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    with urlopen(Request(BASE + path, data=json.dumps(data).encode() if data is not None else None,
                         headers=headers, method=method), timeout=20) as response:
        return json.load(response)


def verify(expected, token):
    me = request('/api/v1/users/me', token=token)
    assert me['id'] == expected['user_id'] and me['city'] == 'Казань'
    booking = request('/api/v1/bookings/' + str(expected['booking_id']), token=token)
    assert booking['status'] == 'active' and booking['price'] == expected['price']
    assert request('/api/v1/notes/' + str(expected['note_id']), token=token)['text'] == 'Recovery verification'
    link = request('/api/v1/files/' + str(expected['file_id']) + '/download-url', token=token)['url']
    parsed = urlparse(link)
    if '/api/' in parsed.path:
        link = BASE + parsed.path + '?' + parsed.query
    with urlopen(link, timeout=20) as response:
        assert hashlib.sha256(response.read()).hexdigest() == expected['sha256']


token = request('/api/v1/auth/login', {'login': 'demo_user', 'password': 'YogaDemo2026!'})['access_token']
if sys.argv[1] == 'prepare':
    me = request('/api/v1/users/me', {'city': 'Казань'}, token, 'PUT')
    mentor = request('/api/v1/mentors', token=token)['items'][0]
    booking = request('/api/v1/bookings', {'mentor_id': mentor['id'],
        'session_date': (datetime.now(timezone.utc)+timedelta(days=12)).isoformat(), 'duration_minutes': 90}, token)
    note = request('/api/v1/notes', {'text': 'Recovery verification'}, token)
    file = request('/api/v1/users/me/files', {'filename': 'recovery.png', 'content_base64': PNG,
        'mime_type': 'image/png', 'category': 'avatar'}, token)
    expected = {'user_id': me['id'], 'booking_id': booking['id'], 'price': booking['price'],
                'note_id': note['id'], 'file_id': file['id'], 'sha256': hashlib.sha256(base64.b64decode(PNG)).hexdigest()}
    verify(expected, token)
    print(json.dumps(expected))
else:
    verify(json.loads(sys.argv[2]), token)
    print('OK: login, profile, booking, note, downloaded file SHA-256')
