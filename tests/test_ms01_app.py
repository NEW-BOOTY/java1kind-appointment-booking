# Copyright © Devin B. Royal. All Rights Reserved.
"""Tests for Appointment Booking Platform (J1K-MS-ABP-001)"""
import sys, os, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

@pytest.fixture
def app():
    import sys as _sys
    _sys.modules.pop('app', None)
    os.environ['DATABASE_URL'] = 'sqlite://'
    from app import create_app, db
    application = create_app(testing=True)
    with application.app_context():
        db.create_all()
        yield application
        db.drop_all()
    os.environ.pop('DATABASE_URL', None)

@pytest.fixture
def client(app): return app.test_client()

@pytest.fixture
def auth_client(app, client):
    from app import db, User
    with app.app_context():
        u = User(username='admin', email='admin@test.com'); u.set_password('pass123')
        db.session.add(u); db.session.commit()
    client.post('/login', data={'username': 'admin', 'password': 'pass123'})
    return client

def test_app_creates(app): assert app is not None
def test_db_init(app):
    from app import User
    with app.app_context(): assert User.query.count() == 0
def test_login_200(client, app):
    from app import db, User
    with app.app_context():
        u = User(username='a', email='a@a.com'); u.set_password('p'); db.session.add(u); db.session.commit()
    assert client.get('/login').status_code == 200
def test_setup_200(client): assert client.get('/setup').status_code == 200
def test_first_run_redirect(client):
    r = client.get('/', follow_redirects=False)
    assert r.status_code in (301, 302) and b'setup' in r.headers.get('Location','').encode()
def test_create_admin(client, app):
    client.post('/setup', data={'username':'admin','email':'a@a.com','password':'p'}, follow_redirects=True)
    from app import User
    with app.app_context(): assert User.query.count() == 1
def test_authenticate(client, app):
    from app import db, User
    with app.app_context():
        u = User(username='admin', email='admin@test.com'); u.set_password('pass')
        db.session.add(u); db.session.commit()
    r = client.post('/login', data={'username':'admin','password':'pass'}, follow_redirects=True)
    assert r.status_code == 200
def test_dashboard_requires_auth(client):
    r = client.get('/', follow_redirects=False); assert r.status_code in (301, 302)
def test_add_client(auth_client, app):
    auth_client.post('/clients', data={'name':'Jane','email':'jane@t.com','phone':'555'}, follow_redirects=True)
    from app import Client
    with app.app_context(): assert Client.query.filter_by(email='jane@t.com').count() == 1
def test_add_service(auth_client, app):
    auth_client.post('/services', data={'name':'Haircut','duration_minutes':'30','price':'25'}, follow_redirects=True)
    from app import Service
    with app.app_context(): assert Service.query.filter_by(name='Haircut').count() == 1
def test_confirmation_code(auth_client, app):
    from app import db, Client, Service, Appointment
    with app.app_context():
        c = Client(name='T', email='t@t.com'); s = Service(name='C')
        db.session.add_all([c,s]); db.session.commit(); cid, sid = c.id, s.id
    auth_client.post('/appointments/new', data={'client_id':str(cid),'service_id':str(sid),'notes':''}, follow_redirects=True)
    with app.app_context():
        a = Appointment.query.first(); assert a and len(a.confirmation_code) == 8
def test_data_persists(app):
    from app import db, Client
    with app.app_context():
        c = Client(name='P', email='p@p.com'); db.session.add(c); db.session.commit(); cid = c.id
    with app.app_context():
        assert db.session.get(Client, cid).name == 'P'
def test_appointment_default_pending(app):
    from app import db, Appointment
    with app.app_context():
        a = Appointment(confirmation_code='AAAA1111'); db.session.add(a); db.session.commit()
        assert Appointment.query.filter_by(status='pending').count() == 1
# Copyright © Devin B. Royal. All Rights Reserved.
