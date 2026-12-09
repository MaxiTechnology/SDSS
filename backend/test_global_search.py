"""Global search against a disposable local PostgreSQL database."""
import os
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
import pytest

import auth
import database
from app import app

pytestmark = pytest.mark.auth_required


def test_search_requires_authentication():
    with TestClient(app) as client:
        assert client.get('/api/search', params={'q': 'project'}).status_code == 401


@pytest.mark.skipif(not os.getenv('SDSS_PROFILE_TEST_DATABASE_URL'), reason='Separate local test database required')
def test_search_groups_limits_permissions_and_literal_input(monkeypatch):
    url = os.environ['SDSS_PROFILE_TEST_DATABASE_URL']
    config = conninfo_to_dict(url)
    assert config.get('host') == '127.0.0.1' and config.get('dbname') == 'ssdss_ui04_isolated'
    schema = 'sdss_search_' + uuid4().hex

    def connect():
        connection = psycopg.connect(url, row_factory=dict_row)
        connection.execute(sql.SQL('SET search_path TO {}').format(sql.Identifier(schema)))
        return connection

    with psycopg.connect(url) as connection:
        connection.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
    monkeypatch.setattr(database, 'connect', connect)
    monkeypatch.setenv('SDSS_ALLOWED_ORIGINS', 'http://127.0.0.1:5173')
    clients = []
    try:
        with connect() as connection:
            database.migrate(connection)
        secret = 'Synthetic search test password 42!'
        auth.bootstrap_administrator('search-admin', 'Search Admin', secret)
        project_ids = [uuid4() for _ in range(7)]
        supplier_id, evaluation_id, report_id = uuid4(), uuid4(), uuid4()
        with connect() as connection:
            for index, project_id in enumerate(project_ids):
                name = 'Widget' if index == 0 else f'Widget project {index}'
                connection.execute('INSERT INTO purchasing_projects(id,name,currency,description) VALUES (%s,%s,%s,%s)',
                                   (project_id, name, 'USD', 'Synthetic description'))
            connection.execute('INSERT INTO project_suppliers(id,project_id,name) VALUES (%s,%s,%s)',
                               (supplier_id, project_ids[0], 'Synthetic supplier'))
            connection.execute('INSERT INTO ranking_runs(id,project_id,context,matrix_revision,snapshot) VALUES (%s,%s,%s,%s,%s)',
                               (evaluation_id, project_ids[0], 'synthetic', 1, Jsonb({})))
            connection.execute('INSERT INTO project_decisions(id,project_id,ranking_id,version,request,snapshot,actor) VALUES (%s,%s,%s,%s,%s,%s,%s)',
                               (report_id, project_ids[0], evaluation_id, 1, Jsonb({}), Jsonb({}), 'Synthetic'))
            for role in ('officer', 'approver'):
                connection.execute('INSERT INTO auth_users(id,username,display_name,role,password_hash,must_change) VALUES (%s,%s,%s,%s,%s,false)',
                                   (uuid4(), role, role, role, auth.HASHER.hash(secret)))

        for username in ('search-admin', 'officer', 'approver'):
            client = TestClient(app, base_url='http://127.0.0.1:5173')
            clients.append(client)
            client.headers['Origin'] = 'http://127.0.0.1:5173'
            assert client.post('/api/auth/login', json={'username': username, 'password': secret}).status_code == 200
            response = client.get('/api/search', params={'q': '  WIDGET  '})
            assert response.status_code == 200, response.text
            results = response.json()
            assert len(results['projects']) == 5
            assert results['projects'][0]['name'] == 'Widget'
            assert results['suppliers'][0]['record_id'] == str(supplier_id)
            assert results['evaluations'][0]['record_id'] == str(evaluation_id)
            assert results['reports'][0]['record_id'] == str(report_id)
            assert 'password' not in response.text.lower()
            assert client.get('/api/search', params={'q': str(report_id)}).json()['reports'][0]['record_id'] == str(report_id)
            assert client.get('/api/search', params={'q': '  x  '}).status_code == 422
            assert client.get('/api/search', params={'q': 'x' * 101}).status_code == 422
            assert all(not values for values in client.get('/api/search', params={'q': "%' OR true --"}).json().values())
    finally:
        for client in clients:
            client.close()
        with psycopg.connect(url) as connection:
            connection.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
