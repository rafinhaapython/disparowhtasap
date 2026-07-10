from database import SessionLocal, engine, Base
import models
import auth

# Garante que as tabelas existem
Base.metadata.create_all(bind=engine)

db = SessionLocal()

ADMIN_EMAIL = "rafinhaa.pacheco@gmail.com"
ADMIN_PASSWORD = "Rafa1607@"

existing = db.query(models.User).filter(models.User.email == ADMIN_EMAIL).first()

if existing:
    print(f"Admin ja existe: {ADMIN_EMAIL}")
else:
    admin = models.User(
        email=ADMIN_EMAIL,
        password=auth.hash_password(ADMIN_PASSWORD),
        is_admin=True,
        is_verified=True,
        credits=99999
    )
    db.add(admin)
    db.commit()
    print(f"Admin criado com sucesso: {ADMIN_EMAIL}")

db.close()