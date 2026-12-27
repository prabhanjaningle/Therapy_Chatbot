from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.user_memory import SchemaBase, ResponseBase


# --------------------------------------------------
# Conversations
# --------------------------------------------------

class ConversationCreate(SchemaBase):
    title: str | None = Field(default=None, max_length=200)


class ConversationResponse(ResponseBase):
    conversation_id: UUID
    user_id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------
# Conversation Messages
# --------------------------------------------------

MessageRole = Literal["user", "assistant"]


class ConversationMessageCreate(SchemaBase):
    role: MessageRole
    content: str = Field(min_length=1)


class ConversationMessageResponse(ResponseBase):
    message_id: UUID
    conversation_id: UUID
    user_id: UUID
    role: MessageRole
    content: str
    sequence_number: int
    created_at: datetime