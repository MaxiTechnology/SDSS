"""Profile validation and opt-in tests against a separate local PostgreSQL database."""
from io import BytesIO
import os
from pathlib import Path
import secrets
import subprocess
import sys
from uuid import uuid4

from fastapi.testclient import TestClient
from PIL import Image
import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row
import pytest

import auth
import database
import user_profile
from app import app

pytestmark = pytest.mark.auth_required


def image_bytes(image_format):
    output = BytesIO()
    Image.new('RGB', (12, 12), (40, 100, 180)).save(output, format=image_format)
    return output.getvalue()


@pytest.mark.parametrize('content_type,image_format', list(user_profile.FORMATS.items()))
def test_image_validation_decodes_and_reencodes_supported_images(content_type, image_format):
    result = user_profile.validate_photo(image_bytes(image_format) + b'extra data', content_type)
    with Image.open(BytesIO(result)) as image:
        image.load()
        assert image.format == image_format
        assert image.size == (12, 12)
    assert not result.endswith(b'extra data')


def test_image_validation_rejects_forged_and_unsupported_content():
    for data, content_type in [
        (b'not an image', 'image/png'),
        (image_bytes('PNG'), 'image/jpeg'),
        (b'<svg></svg>', 'image/svg+xml'),
    ]:
        with pytest.raises(auth.HTTPException) as error:
            user_profile.validate_photo(data, content_type)
        assert error.value.status_code == 422


def test_anonymous_profile_requests_are_rejected():
    client = TestClient(app)
    try:
        for method, path in [('GET', '/api/profile'), ('GET', '/api/profile/photo'),
                             ('PUT', '/api/profile'), ('PUT', '/api/profile/photo'),
                             ('DELETE', '/api/profile/photo')]:
            response = client.request(method, path, headers={'Origin': 'http://127.0.0.1:5173'})
            assert response.status_code == 401
    finally:
        client.close()


@pytest.mark.skipif(not os.getenv('SDSS_PROFILE_TEST_DATABASE_URL'), reason='Separate local profile test database required')
def test_profile_persistence_permissions_and_migrations(monkeypatch):
    url = os.environ['SDSS_PROFILE_TEST_DATABASE_URL']
    config = conninfo_to_dict(url)
    assert config.get('host') == '127.0.0.1' and config.get('dbname') == 'ssdss_ui04_isolated'
    schema = 'sdss_profile_' + uuid4().hex

    def connect():
        connection = psycopg.connect(url, row_factory=dict_row)
        connection.execute(sql.SQL('SET search_path TO {}').format(sql.Identifier(schema)))
        return connection

    with psycopg.connect(url, row_factory=dict_row) as connection:
        connection.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
    monkeypatch.setattr(database, 'connect', connect)
    monkeypatch.setenv('SDSS_ALLOWED_ORIGINS', 'http://127.0.0.1:5173')
    clients = []

    def signed_in(name):
        client = TestClient(app, base_url='http://127.0.0.1:5173')
        clients.append(client)
        client.headers['Origin'] = 'http://127.0.0.1:5173'
        response = client.post('/api/auth/login', json={'username': name, 'password': secret})
        assert response.status_code == 200
        client.headers['X-CSRF-Token'] = response.json()['csrf_token']
        return client

    try:
        with connect() as connection:
            connection.execute('CREATE TABLE sdss_migrations (version integer PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())')
            connection.execute('INSERT INTO sdss_migrations(version) VALUES (16)')
            database.migrate(connection)
        secret = secrets.token_urlsafe(24)
        admin_id = auth.bootstrap_administrator('profile-admin', 'Synthetic Admin', secret)['id']
        project_id = uuid4()
        with connect() as connection:
            connection.execute("INSERT INTO purchasing_projects(id,name,currency) VALUES (%s,'Synthetic preserved project','USD')", (project_id,))
            before_user = connection.execute('SELECT * FROM auth_users WHERE id=%s', (admin_id,)).fetchone()
            before_project = connection.execute('SELECT * FROM purchasing_projects WHERE id=%s', (project_id,)).fetchone()
            connection.execute('DELETE FROM sdss_migrations WHERE version=16')
        admin = signed_in('profile-admin')
        assert admin.get('/api/projects').status_code == 200
        assert admin.get('/api/profile').status_code == 503
        migration = Path(database.__file__).with_name('migrations') / '016_profile_photos.sql'
        for _ in range(2):
            with connect() as connection:
                connection.execute(migration.read_text(encoding='utf-8'))
        assert admin.get('/api/profile').status_code == 200
        with connect() as connection:
            database.migrate(connection)
            assert connection.execute('SELECT version FROM sdss_migrations WHERE version=16').fetchone()['version'] == 16
            assert connection.execute('SELECT version FROM sdss_migrations WHERE version=17').fetchone()['version'] == 17
            assert connection.execute('SELECT max(version) AS version FROM sdss_migrations').fetchone()['version'] == 19
            assert connection.execute('SELECT * FROM auth_users WHERE id=%s', (admin_id,)).fetchone() == before_user
            assert connection.execute('SELECT * FROM purchasing_projects WHERE id=%s', (project_id,)).fetchone() == before_project
        with connect() as connection:
            for role in ('officer', 'approver'):
                connection.execute(
                    'INSERT INTO auth_users(id,username,display_name,role,password_hash,must_change) VALUES (%s,%s,%s,%s,%s,false)',
                    (uuid4(), role, 'Synthetic ' + role, role, auth.HASHER.hash(secret)),
                )

        officer, approver = [signed_in(name) for name in ('officer', 'approver')]
        for client in (admin, officer, approver):
            profile = client.get('/api/profile').json()
            assert profile['photo_version'] is None
            assert 'password' not in str(profile).lower() and 'csrf' not in str(profile).lower()
            assert client.get('/api/profile/photo').status_code == 404
            updated = client.put('/api/profile', json={'display_name': 'Updated name', 'expected_updated_at': profile['updated_at']})
            assert updated.status_code == 200
            assert updated.json()['role'] == profile['role']
            assert client.put('/api/profile', json={'display_name': 'Stale', 'expected_updated_at': profile['updated_at']}).status_code == 409
            assert client.put('/api/profile', json={'display_name': 'Test', 'expected_updated_at': updated.json()['updated_at'], 'role': 'administrator'}).status_code == 422
            assert client.put('/api/profile', json={'display_name': 'Test', 'expected_updated_at': updated.json()['updated_at'], 'user_id': str(uuid4())}).status_code == 422
            rejected = client.put('/api/profile', json={'display_name': 'Test', 'expected_updated_at': updated.json()['updated_at'], 'password': 'synthetic-sensitive-input'})
            assert rejected.status_code == 422 and 'synthetic-sensitive-input' not in rejected.text

        missing_csrf = signed_in('officer')
        missing_csrf.headers.pop('X-CSRF-Token')
        assert missing_csrf.put('/api/profile/photo', content=image_bytes('PNG'), headers={'Content-Type': 'image/png'}).status_code == 403
        officer.headers['Origin'] = 'http://evil.example'
        assert officer.delete('/api/profile/photo').status_code == 403
        officer.headers['Origin'] = 'http://127.0.0.1:5173'
        assert officer.put('/api/profile/photo', content=b'<svg/>', headers={'Content-Type': 'image/png'}).status_code == 422
        assert officer.put('/api/profile/photo', content=b'x' * (user_profile.MAX_PHOTO_BYTES + 1), headers={'Content-Type': 'image/png'}).status_code == 413
        assert officer.put('/api/profile/photo', content=image_bytes('PNG'), headers={'Content-Type': 'image/jpeg'}).status_code == 422
        versions = []
        for content_type, image_format in user_profile.FORMATS.items():
            saved = officer.put('/api/profile/photo', content=image_bytes(image_format), headers={'Content-Type': content_type})
            assert saved.status_code == 200
            versions.append(saved.json()['photo_version'])
            photo = officer.get('/api/profile/photo')
            assert photo.status_code == 200 and photo.headers['content-type'] == content_type
            assert photo.headers['cache-control'] == 'no-store'
            assert photo.headers['x-content-type-options'] == 'nosniff'
            assert admin.get('/api/profile/photo').status_code == 404
        assert len(set(versions)) == 3
        # Fresh application processes must read the same photo from PostgreSQL.
        check = """
import os
from fastapi.testclient import TestClient
from app import app
client = TestClient(app, base_url='http://127.0.0.1:5173')
client.headers['Origin'] = 'http://127.0.0.1:5173'
response = client.post('/api/auth/login', json={'username':'officer','password':os.environ['SDSS_PROFILE_TEST_SECRET']})
assert response.status_code == 200
assert client.get('/api/profile').json()['photo_version'] == os.environ['SDSS_PROFILE_TEST_VERSION']
assert client.get('/api/profile/photo').status_code == 200
client.close()
"""
        environment = os.environ.copy()
        environment.update(DATABASE_URL=url, PGOPTIONS=f'-csearch_path={schema}',
                           SDSS_PROFILE_TEST_SECRET=secret, SDSS_PROFILE_TEST_VERSION=versions[-1])
        for _ in range(2):
            subprocess.run([sys.executable, '-c', check], cwd=Path(__file__).parent,
                           env=environment, check=True, capture_output=True, timeout=30)
        assert officer.post('/api/auth/logout').status_code == 204
        assert officer.get('/api/profile/photo').status_code == 401
        other_browser = signed_in('officer')
        assert other_browser.get('/api/profile').json()['photo_version'] == versions[-1]
        assert other_browser.get('/api/profile/photo').status_code == 200
        assert other_browser.delete('/api/profile/photo').json()['photo_version'] is None
        assert other_browser.get('/api/profile/photo').status_code == 404
        assert approver.get('/api/profile').json()['role'] == 'approver'
    finally:
        for client in clients:
            client.close()
        with psycopg.connect(url, row_factory=dict_row) as connection:
            connection.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
