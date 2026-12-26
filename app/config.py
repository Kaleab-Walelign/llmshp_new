"""Environment and paths for shapefile-backed NRMS LLM API."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Default Afar zonal stats shapefile (override with AFAR_ZONAL_SHP in .env)
DEFAULT_AFAR_SHP = Path(
    os.getenv(
        "AFAR_ZONAL_SHP",
        "/home/kaleabwalelign/Videos/afar_woreda_zonal/afar_woredas_zonal_stats.shp",
    )
).expanduser()

# Database URL for PostgreSQL (used by zonal stats processor and AI tools)
DATABASE_URL = os.getenv("DATABASE_URL", "")

# Ollama API (local)
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen4:35b-a3b")

CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "*").split(",") if o.strip()]

# Cache identical spatial queries (seconds). Set 0 to disable.
TOOL_CACHE_TTL_SECONDS = int(os.getenv("TOOL_CACHE_TTL_SECONDS", "300"))

# Preload shapefiles when the API process starts (avoids first-request disk wait).
PRELOAD_SHAPEFILES = os.getenv(
    "PRELOAD_SHAPEFILES", "true").lower() in ("1", "true", "yes")
