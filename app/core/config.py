import os
from pathlib import Path

from dotenv import load_dotenv

# Locate the project root
BASE_DIR = Path(__file__).resolve().parents[2]

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# Ollama configuration
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3:4b"
)

OLLAMA_TIMEOUT = int(
    os.getenv("OLLAMA_TIMEOUT", "120")
)

# Embedding model configuration
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "BAAI/bge-small-en-v1.5"
)

EMBEDDING_DEVICE = os.getenv(
    "EMBEDDING_DEVICE",
    "cpu"
)

EMBEDDING_DIMENSION = int(
    os.getenv("EMBEDDING_DIMENSION", "384")
)

EMBEDDING_BATCH_SIZE = int(
    os.getenv("EMBEDDING_BATCH_SIZE", "16")
)

EMBEDDING_NORMALIZE = os.getenv(
    "EMBEDDING_NORMALIZE",
    "true"
).lower() == "true"

# ChromaDB configuration
CHROMA_DB_PATH = BASE_DIR / "data" / "processed" / "chroma_db"

CHROMA_COLLECTION_NAME = os.getenv(
    "CHROMA_COLLECTION_NAME",
    "ba_knowledge"
)
# Conversation Memory ChromaDB collection
CONVERSATION_CHROMA_COLLECTION_NAME = os.getenv(
    "CONVERSATION_CHROMA_COLLECTION_NAME",
    "conversation_memory"
)

CHROMA_DISTANCE_METRIC = "cosine"

CHROMA_BATCH_SIZE = int(
    os.getenv("CHROMA_BATCH_SIZE", "100")
)

# PostgreSQL Configuration
DATABASE_URL = os.getenv("DATABASE_URL")

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

# Development frontend identity
DEV_USER_ID = os.getenv("DEV_USER_ID")
