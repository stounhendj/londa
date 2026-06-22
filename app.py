from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from functools import wraps
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'londa-secret-key-2024'
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_HTTPONLY'] = True

# Абсолютный путь к базе данных
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'instance', 'londa.db')
os.makedirs(os.path.dirname(db_path), exist_ok=True)
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ================== МОДЕЛИ ==================

class Appointment(db.Model):
    __tablename__ = 'appointments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    service = db.Column(db.String(100))
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'phone': self.phone,
            'service': self.service or 'Не указано',
            'comment': self.comment or '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else 'Нет даты'
        }

class Service(db.Model):
    __tablename__ = 'services'
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id,
            'category': self.category,
            'name': self.name,
            'price': self.price,
            'description': self.description or '',
            'is_active': self.is_active
        }

# ================== ДЕКОРАТОРЫ ==================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('logged_in'):
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated_function

# ================== МАРШРУТЫ ==================

@app.route('/')
def index():
    return render_template('index.html')

# --- API записей ---
@app.route('/api/appointment', methods=['POST'])
def create_appointment():
    try:
        data = request.get_json()
        print(f"📨 Получены данные: {data}")
        
        if not data:
            return jsonify({'success': False, 'message': 'Нет данных'}), 400
        
        if not data.get('name') or not data.get('phone'):
            return jsonify({'success': False, 'message': 'Заполните имя и телефон'}), 400
        
        appointment = Appointment(
            name=data.get('name', '').strip(),
            phone=data.get('phone', '').strip(),
            service=data.get('service', '').strip(),
            comment=data.get('comment', '').strip()
        )
        
        db.session.add(appointment)
        db.session.commit()
        
        print(f"✅ Запись создана: ID={appointment.id}")
        
        return jsonify({
            'success': True, 
            'message': 'Заявка успешно отправлена!'
        })
    except Exception as e:
        db.session.rollback()
        print(f"❌ Ошибка создания записи: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/appointments', methods=['GET'])
@login_required
def get_appointments():
    try:
        appointments = Appointment.query.order_by(Appointment.created_at.desc()).all()
        return jsonify([app.to_dict() for app in appointments])
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/appointment/<int:id>', methods=['DELETE'])
@login_required
def delete_appointment(id):
    try:
        appointment = Appointment.query.get_or_404(id)
        db.session.delete(appointment)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

# --- API услуг ---
@app.route('/api/services', methods=['GET'])
def get_services():
    services = Service.query.filter_by(is_active=True).order_by(Service.category, Service.name).all()
    categories = {}
    for s in services:
        if s.category not in categories:
            categories[s.category] = []
        categories[s.category].append(s.to_dict())
    return jsonify(categories)

@app.route('/api/services/all', methods=['GET'])
@login_required
def get_all_services():
    services = Service.query.order_by(Service.category, Service.name).all()
    return jsonify([s.to_dict() for s in services])

@app.route('/api/service', methods=['POST'])
@login_required
def create_service():
    data = request.get_json()
    service = Service(
        category=data.get('category', '').strip(),
        name=data.get('name', '').strip(),
        price=data.get('price', '').strip(),
        description=data.get('description', '').strip(),
        is_active=data.get('is_active', True)
    )
    db.session.add(service)
    db.session.commit()
    return jsonify({'success': True, 'data': service.to_dict()})

@app.route('/api/service/<int:id>', methods=['PUT'])
@login_required
def update_service(id):
    service = Service.query.get_or_404(id)
    data = request.get_json()
    service.category = data.get('category', service.category)
    service.name = data.get('name', service.name)
    service.price = data.get('price', service.price)
    service.description = data.get('description', service.description)
    service.is_active = data.get('is_active', service.is_active)
    db.session.commit()
    return jsonify({'success': True, 'data': service.to_dict()})

@app.route('/api/service/<int:id>', methods=['DELETE'])
@login_required
def delete_service(id):
    service = Service.query.get_or_404(id)
    db.session.delete(service)
    db.session.commit()
    return jsonify({'success': True})

# --- Админ-панель ---
@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == 'admin' and password == 'londa2024':
            session['logged_in'] = True
            session['username'] = username
            return redirect(url_for('users_admin'))
        return redirect(url_for('admin_login', error=1))
    return render_template('admin/login.html')

@app.route('/admin/dashboard')
@login_required
def dashboard():
    return render_template('admin/dashboard.html')

@app.route('/admin/services')
@login_required
def services_admin():
    return render_template('admin/services.html')

@app.route('/admin/users')
@login_required
def users_admin():
    return render_template('admin/users.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('admin_login'))

# ================== ИНИЦИАЛИЗАЦИЯ ==================
def init_services():
    if Service.query.count() == 0:
        test_services = [
            Service(category='Стрижки', name='Женская стрижка', price='от 800 ₽', is_active=True),
            Service(category='Стрижки', name='Мужская стрижка', price='от 600 ₽', is_active=True),
            Service(category='Стрижки', name='Детская стрижка', price='от 500 ₽', is_active=True),
            Service(category='Окрашивание', name='Окрашивание в один тон', price='от 2500 ₽', is_active=True),
            Service(category='Окрашивание', name='Балаяж', price='от 3500 ₽', is_active=True),
            Service(category='Окрашивание', name='Шатуш', price='от 3500 ₽', is_active=True),
            Service(category='Укладки', name='Повседневная укладка', price='от 1000 ₽', is_active=True),
            Service(category='Укладки', name='Вечерняя укладка', price='от 2000 ₽', is_active=True),
            Service(category='Уход', name='Восстановление волос', price='от 1500 ₽', is_active=True),
            Service(category='Уход', name='Ботокс для волос', price='от 3000 ₽', is_active=True),
            Service(category='Причёски', name='Свадебная причёска', price='от 3000 ₽', is_active=True),
            Service(category='Причёски', name='Вечерняя причёска', price='от 2500 ₽', is_active=True),
        ]
        for s in test_services:
            db.session.add(s)
        db.session.commit()
        print(f"✅ Добавлено {len(test_services)} тестовых услуг")

@app.route('/test/services')
def test_services():
    """Тестовый маршрут для проверки услуг"""
    services = Service.query.all()
    return jsonify([s.to_dict() for s in services])

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        init_services()
        print("🚀 Сервер запущен!")
        print("📋 База данных готова")
    app.run(debug=True, host='0.0.0.0', port=8000)