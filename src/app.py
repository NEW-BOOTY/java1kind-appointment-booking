# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""
JAVA1KIND™ Appointment Booking Platform
Product ID: J1K-MS-ABP-001
Version: 1.0.0
"""
import os, secrets
from pathlib import Path
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

DATA_DIR = Path(os.environ.get('DATA_DIR', Path.home() / '.java1kind' / 'J1K-MS-ABP-001'))
DATA_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{DATA_DIR}/app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['BRAND_NAME'] = os.environ.get('BRAND_NAME', 'Appointment Booking')

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def set_password(self, p): self.password_hash = generate_password_hash(p)
    def check_password(self, p): return check_password_hash(self.password_hash, p)

class Client(db.Model):
    __tablename__ = 'clients'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(40))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Service(db.Model):
    __tablename__ = 'services'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    duration_minutes = db.Column(db.Integer, default=60)
    price = db.Column(db.Float, default=0.0)
    is_active = db.Column(db.Boolean, default=True)

class Appointment(db.Model):
    __tablename__ = 'appointments'
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'))
    service_id = db.Column(db.Integer, db.ForeignKey('services.id'))
    confirmation_code = db.Column(db.String(20), unique=True, nullable=False)
    scheduled_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='pending')
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class AvailabilitySlot(db.Model):
    __tablename__ = 'availability_slots'
    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id'))
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    is_available = db.Column(db.Boolean, default=True)


@login_manager.user_loader
def load_user(uid): return db.session.get(User, int(uid))

def first_run(): return User.query.count() == 0

@app.before_request
def check_setup():
    if request.endpoint in ('setup', 'static'): return
    if first_run(): return redirect(url_for('setup'))

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    if not first_run(): return redirect(url_for('dashboard'))
    if request.method == 'POST':
        u, e, p = request.form.get('username','').strip(), request.form.get('email','').strip(), request.form.get('password','')
        if not (u and e and p):
            flash('All fields required.', 'error')
            return render_template('setup.html', brand=app.config['BRAND_NAME'])
        user = User(username=u, email=e); user.set_password(p)
        db.session.add(user); db.session.commit()
        flash('Admin created. Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('setup.html', brand=app.config['BRAND_NAME'])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username','').strip()).first()
        if user and user.check_password(request.form.get('password','')):
            login_user(user); return redirect(url_for('dashboard'))
        flash('Invalid credentials.', 'error')
    return render_template('login.html', brand=app.config['BRAND_NAME'])

@app.route('/logout')
@login_required
def logout(): logout_user(); return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    stats = dict(
        total=Appointment.query.count(),
        pending=Appointment.query.filter_by(status='pending').count(),
        confirmed=Appointment.query.filter_by(status='confirmed').count(),
        clients=Client.query.count(),
        services=Service.query.count(),
    )
    recent = Appointment.query.order_by(Appointment.created_at.desc()).limit(5).all()
    return render_template('dashboard.html', brand=app.config['BRAND_NAME'], stats=stats, recent=recent)

@app.route('/clients', methods=['GET', 'POST'])
@login_required
def clients():
    if request.method == 'POST':
        n, e = request.form.get('name','').strip(), request.form.get('email','').strip()
        if n and e:
            db.session.add(Client(name=n, email=e, phone=request.form.get('phone',''))); db.session.commit()
            flash('Client added.', 'success')
    return render_template('clients.html', brand=app.config['BRAND_NAME'],
                           clients=Client.query.order_by(Client.created_at.desc()).all())

@app.route('/services', methods=['GET', 'POST'])
@login_required
def services():
    if request.method == 'POST':
        n = request.form.get('name','').strip()
        if n:
            db.session.add(Service(name=n, duration_minutes=int(request.form.get('duration_minutes',60)),
                                   price=float(request.form.get('price',0)))); db.session.commit()
            flash('Service added.', 'success')
    return render_template('services.html', brand=app.config['BRAND_NAME'],
                           services=Service.query.filter_by(is_active=True).all())

@app.route('/appointments')
@login_required
def appointments():
    return render_template('appointments.html', brand=app.config['BRAND_NAME'],
                           appointments=Appointment.query.order_by(Appointment.created_at.desc()).all())

@app.route('/appointments/new', methods=['GET', 'POST'])
@login_required
def new_appointment():
    if request.method == 'POST':
        cid, sid = request.form.get('client_id'), request.form.get('service_id')
        scheduled_at = None
        raw_when = request.form.get('scheduled_at','').strip()
        if raw_when:
            try:
                scheduled_at = datetime.strptime(raw_when, '%Y-%m-%dT%H:%M')
            except ValueError:
                flash('Invalid appointment date/time.', 'error')
                return redirect(url_for('new_appointment'))
        if cid and sid:
            code = secrets.token_hex(4).upper()
            db.session.add(Appointment(client_id=int(cid), service_id=int(sid),
                                       confirmation_code=code, scheduled_at=scheduled_at,
                                       notes=request.form.get('notes',''))); db.session.commit()
            flash(f'Booked! Confirmation: {code}', 'success')
            return redirect(url_for('appointments'))
    return render_template('new_appointment.html', brand=app.config['BRAND_NAME'],
                           clients=Client.query.all(),
                           services=Service.query.filter_by(is_active=True).all())

def create_app(testing=False):
    if testing:
        app.config.update(TESTING=True, SQLALCHEMY_DATABASE_URI='sqlite:///:memory:', WTF_CSRF_ENABLED=False)
    with app.app_context(): db.create_all()
    return app

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5101)), debug=False)
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
