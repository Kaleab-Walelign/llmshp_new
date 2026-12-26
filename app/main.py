"""
LLMSHP — FastAPI NRMS assistant (zonal shapefile + database backend).

Run: ./run.sh
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.ai import get_chat_manager
from app.config import CORS_ORIGINS, PRELOAD_SHAPEFILES
from app.detection import TOPIC_TO_LAYERS, detect_admin_level, detect_layers
from app.layers import LAYER_CLASSIFY
from app.regions import (
    ACTIVE_REGIONS,
    PLANNED_REGIONS,
    REGION_REGISTRY,
    detect_region,
)
from app.schemas import AnalyzeRequest, ChatRequest, ChatResponse
from app.shapefile_store import clear_cache, preload_active_regions
from app.spatial import clear_spatial_cache, run_spatial_analysis
from app.tools import (
    compare_woredas,
    get_region_report,
    get_woreda_report,
    get_zone_report,
    get_time_series,
    list_indicators,
    list_dates,
    list_admin_units,
)

STATIC = Path(__file__).resolve().parent.parent / "static"
STATIC.mkdir(exist_ok=True)

_log = logging.getLogger("llmshp")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if PRELOAD_SHAPEFILES:
        try:
            preload_active_regions()
        except Exception as exc:
            _log.warning("Shapefile preload failed (first request may be slower): %s", exc)
    yield


app = FastAPI(
    title="NRMS LLMSHP (shapefile zonal + database)",
    description="Fast NRMS assistant — shapefile snapshots + PostgreSQL time-series",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")


def _safe(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_safe(v) for v in obj]
    return obj


@app.get("/")
def root():
    return {
        "service": "NRMS LLMSHP (shapefile zonal + database)",
        "docs": "/docs",
        "assistant": "/assistant",
        "active_regions": ACTIVE_REGIONS,
        "planned_regions": PLANNED_REGIONS,
    }


@app.get("/health")
def health():
    return {"status": "ok", "ollama": True}


@app.post("/aiapi/admin/reload-shapefiles")
def reload_shapefiles():
    clear_cache()
    clear_spatial_cache()
    return {"status": "shapefile + spatial caches cleared"}


@app.get("/assistant")
def assistant_page():
    page = STATIC / "assistant.html"
    if not page.is_file():
        raise HTTPException(404, "static/assistant.html missing")
    return FileResponse(page)


@app.get("/aiapi/regions")
def api_regions():
    return [
        {
            "key": k,
            "name": v["display_name"],
            "status": v["status"],
            "shapefile": v.get("shapefile"),
            "layers": list(v.get("layers", {}).keys()),
        }
        for k, v in REGION_REGISTRY.items()
    ]


@app.get("/aiapi/layers")
def api_layers():
    return {"layer_keys": list(LAYER_CLASSIFY.keys()), "topics": TOPIC_TO_LAYERS}


@app.get("/aiapi/detect")
def api_detect(q: str = Query(...)):
    rk = detect_region(q)
    return {
        "region_key": rk,
        "region_name": REGION_REGISTRY[rk]["display_name"],
        "layers": detect_layers(q, rk),
        "admin_level": detect_admin_level(q),
    }


@app.post("/aiapi/chat", response_model=ChatResponse)
def api_chat(body: ChatRequest):
    out = get_chat_manager().ask(body.message.strip(), body.session_id)
    if out["error"] and not out["reply"]:
        raise HTTPException(503, out["error"])
    return ChatResponse(**out)


@app.post("/aiapi/chat/session")
def api_new_session():
    return {"session_id": get_chat_manager().new_session()}


@app.post("/aiapi/chat/session/{session_id}/reset")
def api_reset(session_id: str):
    get_chat_manager().reset(session_id)
    return {"session_id": session_id, "reset": True}


# Shapefile-based endpoints (existing)
@app.get("/aiapi/reports/woreda")
def api_woreda(woreda: str, layers: str = "summary", region: str = "auto"):
    return _safe(get_woreda_report(woreda, layers=layers, region=region))


@app.get("/aiapi/reports/zone")
def api_zone(zone: str, layers: str = "summary", region: str = "auto"):
    return _safe(get_zone_report(zone, layers=layers, region=region))


@app.get("/aiapi/reports/region")
def api_region(region: str = "Afar", layers: str = "summary"):
    return _safe(get_region_report(region, layers=layers))


@app.get("/aiapi/reports/compare")
def api_compare(woredas: str, layer: str = "rangeland", region: str = "auto"):
    return _safe(compare_woredas(woredas, layer=layer, region=region))


# NEW: Database-backed endpoints with time-series support
@app.get("/aiapi/db/reports/woreda")
def api_db_woreda(
    woreda: str,
    layers: str = "summary",
    region: str = "auto",
    obs_date: str | None = None,
):
    return _safe(get_woreda_report(woreda, layers=layers, region=region, use_database=True, obs_date=obs_date))


@app.get("/aiapi/db/reports/zone")
def api_db_zone(
    zone: str,
    layers: str = "summary",
    region: str = "auto",
    obs_date: str | None = None,
):
    return _safe(get_zone_report(zone, layers=layers, region=region, use_database=True, obs_date=obs_date))


@app.get("/aiapi/db/reports/region")
def api_db_region(
    region: str = "Afar",
    layers: str = "summary",
    obs_date: str | None = None,
):
    return _safe(get_region_report(region, layers=layers, use_database=True, obs_date=obs_date))


@app.get("/aiapi/db/reports/compare")
def api_db_compare(
    woredas: str,
    layer: str = "rangeland",
    region: str = "auto",
    obs_date: str | None = None,
):
    return _safe(compare_woredas(woredas, layer=layer, region=region, use_database=True, obs_date=obs_date))


@app.get("/aiapi/db/time-series")
def api_time_series(
    indicator: str,
    area_name: str,
    admin_level: str = "woreda",
    region: str | None = None,
    zone: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 50,
):
    return _safe(get_time_series(indicator, area_name, admin_level, region, zone, start_date, end_date, limit))


@app.get("/aiapi/db/indicators")
def api_list_indicators():
    return _safe(list_indicators())


@app.get("/aiapi/db/dates")
def api_list_dates(indicator: str):
    return _safe(list_dates(indicator))


@app.get("/aiapi/db/admin-units")
def api_list_admin_units(admin_level: str = "woreda", region: str | None = None, zone: str | None = None):
    return _safe(list_admin_units(admin_level, region, zone))


@app.get("/aiapi/analyze")
def api_analyze_get(
    area_name: str,
    region: str = "auto",
    layers: str = "summary",
    admin_level: str | None = None,
):
    return api_analyze_post(
        AnalyzeRequest(
            area_name=area_name,
            region=region,
            layers=layers,
            admin_level=admin_level,
        )
    )


@app.post("/aiapi/analyze")
def api_analyze_post(body: AnalyzeRequest):
    rk = body.region if body.region in REGION_REGISTRY else detect_region(
        f"{body.area_name} {body.layers}"
    )
    admin = body.admin_level or detect_admin_level(f"{body.area_name} {body.layers}")
    lkeys = detect_layers(body.layers, rk)
    explicit = [
        x.strip()
        for x in body.layers.split(",")
        if x.strip() in REGION_REGISTRY[rk]["layers"]
    ]
    if explicit:
        lkeys = explicit
    return _safe(run_spatial_analysis(body.area_name, lkeys, rk, admin))
