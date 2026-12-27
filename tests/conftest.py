import pytest

from app.database.db import TestSessionLocal
from app.database.models import User
from app.rag.conversation_vector_store import ConversationVectorStore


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

@pytest.fixture
def conversation_store(tmp_path):
    store = ConversationVectorStore(
        db_path=tmp_path / "test_chroma_db"
    )
    store.initialize_collection()

    yield store