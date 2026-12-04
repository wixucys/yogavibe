"""Create isolated demonstration accounts; never changes existing accounts."""
from app import crud, schemas
from app.database import SessionLocal, initialize_database

initialize_database()
with SessionLocal() as db:
    for username, role in [('demo_user', 'user'), ('demo_mentor', 'mentor'), ('demo_admin', 'admin')]:
        user = crud.user_crud.get_user_by_username(db, username)
        if user is None:
            user = crud.user_crud.create_user(db, schemas.UserCreate(
                username=username, email=username + '@example.com', password='YogaDemo2026!'),
                role=role, is_active=True)
        if role == 'mentor' and crud.mentor_crud.get_mentor_by_user_id(db, user.id) is None:
            crud.mentor_crud.create_mentor(db, schemas.MentorCreate(
                user_id=user.id, name='Демо ментор', description='Учебный профиль',
                gender='female', city='Москва', price=1500, yoga_style='Хатха',
                experience_years=5, is_available=True))
print('Demo accounts ready; password for newly created accounts: YogaDemo2026!')
