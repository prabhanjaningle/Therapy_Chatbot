import pytest

from app.database.db import TestSessionLocal
from app.database.models import User


@pytest.fixture
def db():
    session = TestSessionLocal()

    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def test_user(db):
    user = User()
    db.add(user)
    db.commit()
    db.refresh(user)

    yield user

    db.delete(user)
    db.commit()
