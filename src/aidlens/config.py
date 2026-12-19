"""Shared model settings. Never print the provider credential."""
import os
import sys
from pathlib import Path

from dotenv import dotenv_values

# Apply before importing the native FAISS and PyTorch runtimes on macOS.
if sys.platform == "darwin":
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

ROOT = Path(__file__).resolve().parents[2]
EMBEDDING_MODEL = "intfloat/multilingual-e5-base"
EMBEDDING_REVISION = "d128750597153bb5987e10b1c3493a34e5a4502a"
OPENROUTER_URL = "https://openrouter.ai/api/v1"


def provider_settings():
    local = dotenv_values(ROOT / ".env", interpolate=False)

    def value(name):
        return (os.getenv(name) or local.get(name) or "").strip()

    return value("OPENROUTER_MODEL"), value("OPENROUTER_API_KEY")
