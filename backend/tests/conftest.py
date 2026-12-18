import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# Ensure settings can be constructed during tests.
os.environ.setdefault("CORS_ORIGINS", "http://localhost:3000")
