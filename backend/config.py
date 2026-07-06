"""
Prioritize.ai — Application Configuration

Loads settings from .env and initializes Firebase/Firestore.
Supports a "mock" mode for testing without real credentials.
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load .env from the backend directory
_backend_dir = Path(__file__).resolve().parent
load_dotenv(_backend_dir / ".env")


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    gemini_api_key: str = "mock"
    firebase_credentials_path: str = "mock"
    firebase_project_id: str = "prioritize-ai-mock"
    max_audio_size_mb: int = 10

    @property
    def is_mock_mode(self) -> bool:
        """True when running with mock credentials (no real APIs)."""
        return self.gemini_api_key.lower() == "mock"

    @property
    def is_firebase_mock(self) -> bool:
        """True when running without real Firestore."""
        return self.firebase_credentials_path.lower() == "mock"

    @property
    def max_audio_bytes(self) -> int:
        return self.max_audio_size_mb * 1024 * 1024

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Singleton settings instance
settings = Settings()


def init_firestore():
    """
    Initialize and return a Firestore client.
    Returns None in mock mode (services will use in-memory storage).
    """
    if settings.is_firebase_mock:
        print("[MOCK] Firestore disabled -- using in-memory storage")
        return None

    import firebase_admin
    from firebase_admin import credentials, firestore

    # Only initialize if not already done
    if not firebase_admin._apps:
        cred = credentials.Certificate(settings.firebase_credentials_path)
        firebase_admin.initialize_app(cred, {
            "projectId": settings.firebase_project_id,
        })

    return firestore.client()
