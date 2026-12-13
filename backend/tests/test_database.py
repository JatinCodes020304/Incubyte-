from app.database import Base, create_database_engine
from app.models import User
from sqlalchemy.orm import Session


def test_sqlite_file_persists_data_and_enforces_foreign_keys(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'persistent.db'}"
    first_engine = create_database_engine(database_url)
    Base.metadata.create_all(first_engine)

    with Session(first_engine) as session:
        user = User(email="persistent@example.com", hashed_password="hash", role="USER")
        session.add(user)
        session.commit()
        user_id = user.id

    with first_engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
    first_engine.dispose()

    second_engine = create_database_engine(database_url)
    with Session(second_engine) as session:
        assert session.get(User, user_id).email == "persistent@example.com"
    second_engine.dispose()
