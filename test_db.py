from app import app, db, Appointment, Service

with app.app_context():
    # Проверяем записи
    appointments = Appointment.query.all()
    print(f"Всего записей: {len(appointments)}")
    for app in appointments:
        print(f"ID: {app.id}, Имя: {app.name}, Телефон: {app.phone}, Дата: {app.created_at}")
    
    # Проверяем услуги
    services = Service.query.all()
    print(f"\nВсего услуг: {len(services)}")
    for s in services:
        print(f"ID: {s.id}, Категория: {s.category}, Название: {s.name}")