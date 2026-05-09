"""Shared pytest fixtures for CyberGuard test suite."""

import os
import pytest
from pathlib import Path


@pytest.fixture(scope="session")
def base_dir() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session")
def data_dir(base_dir: Path) -> Path:
    return base_dir / "data"


@pytest.fixture(scope="session")
def models_dir(data_dir: Path) -> Path:
    return data_dir / "models"


@pytest.fixture(scope="session")
def groq_api_key() -> str:
    """Return the Groq API key from environment, or empty string."""
    return os.getenv("GROQ_API_KEY", "")


@pytest.fixture(scope="session")
def has_groq(groq_api_key: str) -> bool:
    """True if a Groq API key is available."""
    return bool(groq_api_key)
