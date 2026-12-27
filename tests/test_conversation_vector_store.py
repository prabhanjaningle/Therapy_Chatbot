import numpy as np
from uuid import uuid4


def test_add_message_to_vector_store(conversation_store):
    user_id = uuid4()
    conversation_id = uuid4()
    message_id = uuid4()

    embedding = np.random.rand(384).astype(np.float32)

    metadata = {
        "user_id": str(user_id),
        "conversation_id": str(conversation_id),
        "role": "user",
        "created_at": "2026-12-27T10:00:00",
        "sequence_number": 1,
    }

    conversation_store.add_message(
        message_id=message_id,
        content="I went for a morning walk today.",
        embedding=embedding,
        metadata=metadata,
    )

    collection = conversation_store.get_collection()

    assert collection.count() == 1

    result = collection.get(
        ids=[str(message_id)],
        include=["documents", "metadatas"],
    )

    assert result["documents"][0] == "I went for a morning walk today."
    assert result["metadatas"][0]["user_id"] == str(user_id)

def test_search_respects_user_isolation(conversation_store):
    user_1 = uuid4()
    user_2 = uuid4()

    embedding_1 = np.zeros(384, dtype=np.float32)
    embedding_1[0] = 1.0

    embedding_2 = np.zeros(384, dtype=np.float32)
    embedding_2[1] = 1.0

    conversation_store.add_message(
        message_id=uuid4(),
        content="I enjoy morning walks.",
        embedding=embedding_1,
        metadata={
            "user_id": str(user_1),
            "conversation_id": str(uuid4()),
            "role": "user",
            "created_at": "2026-12-27T10:00:00",
            "sequence_number": 1,
        },
    )

    conversation_store.add_message(
        message_id=uuid4(),
        content="I enjoy reading books.",
        embedding=embedding_2,
        metadata={
            "user_id": str(user_2),
            "conversation_id": str(uuid4()),
            "role": "user",
            "created_at": "2026-12-27T10:00:00",
            "sequence_number": 1,
        },
    )

    results = conversation_store.search(
        query_embedding=embedding_1,
        user_id=user_1,
        top_k=5,
    )

    assert len(results["ids"][0]) == 1
    assert results["documents"][0][0] == "I enjoy morning walks."
    assert results["metadatas"][0][0]["user_id"] == str(user_1)

def test_delete_message_from_vector_store(conversation_store):
    message_id = uuid4()

    embedding = np.random.rand(384).astype(np.float32)

    metadata = {
        "user_id": str(uuid4()),
        "conversation_id": str(uuid4()),
        "role": "user",
        "created_at": "2026-12-27T10:00:00",
        "sequence_number": 1,
    }

    conversation_store.add_message(
        message_id=message_id,
        content="Test message for deletion.",
        embedding=embedding,
        metadata=metadata,
    )

    assert conversation_store.get_collection().count() == 1

    conversation_store.delete_message(message_id)

    assert conversation_store.get_collection().count() == 0

def test_delete_conversation_from_vector_store(conversation_store):
    user_id = uuid4()
    conversation_id = uuid4()

    for sequence in range(1, 3):
        conversation_store.add_message(
            message_id=uuid4(),
            content=f"Test conversation message {sequence}.",
            embedding=np.random.rand(384).astype(np.float32),
            metadata={
                "user_id": str(user_id),
                "conversation_id": str(conversation_id),
                "role": "user",
                "created_at": "2026-12-27T10:00:00",
                "sequence_number": sequence,
            },
        )

    assert conversation_store.get_collection().count() == 2

    conversation_store.delete_conversation(
        user_id=user_id,
        conversation_id=conversation_id,
    )

    assert conversation_store.get_collection().count() == 0