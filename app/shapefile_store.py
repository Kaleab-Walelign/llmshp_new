"""Load and cache GeoDataFrames per region (fast repeated queries)."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

import geopandas as gpd

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_cache: dict[str, gpd.GeoDataFrame] = {}


def _read_shp(path: str) -> gpd.GeoDataFrame:
    """Use Pyogrio when available — noticeably faster than legacy Fiona for large shapefiles."""
    p = Path(path)
    try:
        return gpd.read_file(p, engine="pyogrio")
    except Exception as e:
        logger.debug("pyogrio read failed (%s), falling back to default engine", e)
        return gpd.read_file(p)


def get_gdf(region_key: str, shapefile_path: str) -> gpd.GeoDataFrame:
    path = str(Path(shapefile_path).resolve())
    cache_key = f"{region_key}:{path}"
    with _lock:
        if cache_key not in _cache:
            if not Path(path).is_file():
                raise FileNotFoundError(f"Shapefile not found: {path}")
            logger.info("Loading shapefile for %s: %s", region_key, path)
            _cache[cache_key] = _read_shp(path)
        return _cache[cache_key]


def clear_cache() -> None:
    with _lock:
        _cache.clear()


def preload_active_regions() -> None:
    """Load all active region shapefiles into RAM at startup (first chat is not disk-bound).
    Silently skips regions where shapefile is not found (for database-only deployments)."""
    from app.regions import REGION_REGISTRY

    for key, reg in REGION_REGISTRY.items():
        if reg.get("status") != "active":
            continue
        shp = reg.get("shapefile")
        if shp:
            try:
                get_gdf(key, str(shp))
            except FileNotFoundError:
                logger.warning("Shapefile not found for %s, skipping preload: %s", key, shp)
    logger.info("Shapefile preload finished (%s regions in cache)", len(_cache))
