from getpass import getpass

from app.database import Base, SessionLocal, engine
from app.models import User
from app.routers.auth import password_hash


def main() -> None:
    email = input("Admin email: ").strip().lower()
    password = getpass("Admin password (min 12 characters): ")
    if len(password) < 12:
        raise SystemExit("Password must be at least 12 characters")
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        user = session.query(User).filter_by(email=email).one_or_none()
        if user is None:
            user = User(email=email, hashed_password=password_hash.hash(password), role="ADMIN")
            session.add(user)
        else:
            user.role = "ADMIN"
        session.commit()
    print(f"Administrator access enabled for {email}")


if __name__ == "__main__":
    main()
