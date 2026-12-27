from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import Conversation, ConversationMessage


def create_conversation(
    db: Session,
    user_id: UUID,
    title: str | None = None,
) -> Conversation:

    conversation = Conversation(
        user_id=user_id,
        title=title,
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


def get_conversation(
    db: Session,
    user_id: UUID,
    conversation_id: UUID,
) -> Conversation | None:

    statement = select(Conversation).where(
        Conversation.conversation_id == conversation_id,
        Conversation.user_id == user_id,
    )

    return db.scalar(statement)


def list_conversations(
    db: Session,
    user_id: UUID,
) -> list[Conversation]:

    statement = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )

    return list(db.scalars(statement).all())


def add_message(
    db: Session,
    user_id: UUID,
    conversation_id: UUID,
    role: str,
    content: str,
) -> ConversationMessage | None:

    # Lock the conversation row to prevent concurrent
    # messages from receiving the same sequence number.
    conversation = db.scalar(
        select(Conversation)
        .where(
            Conversation.conversation_id == conversation_id,
            Conversation.user_id == user_id,
        )
        .with_for_update()
    )

    if conversation is None:
        return None

    latest_sequence = db.scalar(
        select(func.max(ConversationMessage.sequence_number))
        .where(
            ConversationMessage.conversation_id == conversation_id,
            ConversationMessage.user_id == user_id,
        )
    )

    next_sequence = (latest_sequence or 0) + 1

    message = ConversationMessage(
        conversation_id=conversation_id,
        user_id=user_id,
        role=role,
        content=content,
        sequence_number=next_sequence,
    )

    db.add(message)
    conversation.updated_at = func.now()
    db.commit()
    db.refresh(message)

    return message

def save_safety_exchange(
    db: Session,
    user_id: UUID,
    user_content: str,
    assistant_content: str,
    conversation_id: UUID | None = None,
    title: str | None = None,
) -> tuple[Conversation, ConversationMessage, ConversationMessage] | None:
    """
    Persist a safety-intercepted exchange atomically in PostgreSQL.

    Safety exchanges are intentionally not indexed in ChromaDB.
    """

    try:
        # Step 1: Find or create the conversation.
        if conversation_id is None:
            conversation = Conversation(
                user_id=user_id,
                title=title,
            )
            db.add(conversation)
            db.flush()

        else:
            conversation = db.scalar(
                select(Conversation)
                .where(
                    Conversation.conversation_id == conversation_id,
                    Conversation.user_id == user_id,
                )
                .with_for_update()
            )

            if conversation is None:
                db.rollback()
                return None

        # Step 2: Determine the next sequence number.
        latest_sequence = db.scalar(
            select(func.max(ConversationMessage.sequence_number))
            .where(
                ConversationMessage.conversation_id
                == conversation.conversation_id,
                ConversationMessage.user_id == user_id,
            )
        )

        next_sequence = (latest_sequence or 0) + 1

        # Step 3: Create both messages.
        user_message = ConversationMessage(
            conversation_id=conversation.conversation_id,
            user_id=user_id,
            role="user",
            content=user_content,
            is_indexable=False,
            sequence_number=next_sequence,
        )

        assistant_message = ConversationMessage(
            conversation_id=conversation.conversation_id,
            user_id=user_id,
            role="assistant",
            content=assistant_content,
            is_indexable=False,
            sequence_number=next_sequence + 1,
        )

        db.add_all([user_message, assistant_message])

        # Step 4: Update conversation timestamp.
        conversation.updated_at = func.now()

        # Step 5: Commit the complete exchange once.
        db.commit()

        db.refresh(conversation)
        db.refresh(user_message)
        db.refresh(assistant_message)

        return conversation, user_message, assistant_message

    except Exception:
        db.rollback()
        raise

def get_message(
    db: Session,
    user_id: UUID,
    message_id: UUID,
) -> ConversationMessage | None:

    statement = select(ConversationMessage).where(
        ConversationMessage.message_id == message_id,
        ConversationMessage.user_id == user_id,
    )

    return db.scalar(statement)


def get_conversation_messages(
    db: Session,
    user_id: UUID,
    conversation_id: UUID,
) -> list[ConversationMessage]:

    statement = (
        select(ConversationMessage)
        .where(
            ConversationMessage.conversation_id == conversation_id,
            ConversationMessage.user_id == user_id,
        )
        .order_by(ConversationMessage.sequence_number.asc())
    )

    return list(db.scalars(statement).all())


def delete_message(
    db: Session,
    user_id: UUID,
    message_id: UUID,
) -> bool:

    message = get_message(db, user_id, message_id)

    if message is None:
        return False

    db.delete(message)
    db.commit()

    return True


def delete_conversation(
    db: Session,
    user_id: UUID,
    conversation_id: UUID,
) -> bool:

    conversation = get_conversation(
        db,
        user_id,
        conversation_id,
    )

    if conversation is None:
        return False

    db.delete(conversation)
    db.commit()

    return True
def get_all_messages(
    db: Session,
) -> list[ConversationMessage]:

    statement = (
        select(ConversationMessage)
        .where(ConversationMessage.is_indexable.is_(True))
        .order_by(
            ConversationMessage.created_at.asc(),
            ConversationMessage.sequence_number.asc(),
        )
    )

    return list(db.scalars(statement).all())