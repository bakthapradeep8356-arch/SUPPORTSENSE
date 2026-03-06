"""Centralized runtime settings for SupportSense AI."""

import os
from pathlib import Path


# Base paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "Logs"

# Flask runtime
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8000"))
APP_DEBUG = os.getenv("APP_DEBUG", "true").lower() == "true"

# RAG runtime
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "rough")
PINECONE_NAMESPACE = os.getenv("PINECONE_NAMESPACE", "dataset_docs")
RETRIEVER_K = int(os.getenv("RETRIEVER_K", "5"))
RETRIEVER_SCORE_THRESHOLD = float(os.getenv("RETRIEVER_SCORE_THRESHOLD", "0.7"))

# Dataset ingestion
DATASET_MANIFEST_FILE = DATA_DIR / ".dataset_manifest.json"
DATASET_CHUNK_SIZE = int(os.getenv("DATASET_CHUNK_SIZE", "500"))
DATASET_CHUNK_OVERLAP = int(os.getenv("DATASET_CHUNK_OVERLAP", "50"))

# Auth/session
TOKEN_EXPIRY_HOURS = int(os.getenv("TOKEN_EXPIRY_HOURS", "24"))
TOKENS_FILE = DATA_DIR / "tokens.json"
