"""Zonal stats from pre-aggregated shapefile rows (fast — no WCS/rasters)."""

from __future__ import annotations

import copy
import logging
import threading
import time
from typing import Any

import pandas as pd

from app.config import TOOL_CACHE_TTL_SECONDS
from app.layers import LAYER_CLASSIFY, LAYER_DESCRIBE
from app.regions import REGION_REGISTRY, validate_shapefile_for_region
from app.shapefile_store import get_gdf

logger = logging.getLogger(__name__)

_spatial_cache: dict[tuple, tuple[float, dict[str, Any]]] = {}
_spatial_lock = threading.Lock()


def _spatial_cache_key(
    area_name: str,
    layer_keys: list[str],
    region_key: str,
    admin_level: str,
) -> tuple:
    return (
        region_key,
        admin_level,
        area_name.strip().lower(),
        tuple(sorted(layer_keys)),
    )


def _get_cached(key: tuple) -> dict[str, Any] | None:
    if TOOL_CACHE_TTL_SECONDS <= 0:
        return None
    now = time.monotonic()
    with _spatial_lock:
        hit = _spatial_cache.get(key)
        if not hit:
            return None
        expires_at, payload = hit
        if expires_at < now:
            del _spatial_cache[key]
            return None
        return copy.deepcopy(payload)


def _set_cached(key: tuple, payload: dict[str, Any]) -> None:
    if TOOL_CACHE_TTL_SECONDS <= 0:
        return
    expires_at = time.monotonic() + TOOL_CACHE_TTL_SECONDS
    with _spatial_lock:
        _spatial_cache[key] = (expires_at, copy.deepcopy(payload))
        # avoid unbounded growth
        if len(_spatial_cache) > 2000:
            _spatial_cache.clear()


def clear_spatial_cache() -> None:
    with _spatial_lock:
        _spatial_cache.clear()


def _weighted_mean(values: pd.Series, weights: pd.Series) -> float:
    v = pd.to_numeric(values, errors="coerce")
    w = pd.to_numeric(weights, errors="coerce").fillna(0.0)
    mask = v.notna() & (w > 0)
    if not mask.any():
        return float(v.mean()) if v.notna().any() else float("nan")
    return float((v[mask] * w[mask]).sum() / w[mask].sum())


def run_spatial_analysis(
    area_name: str,
    layer_keys: list[str],
    region_key: str,
    admin_level: str = "woreda",
    visualize: bool = False,
) -> dict[str, Any]:
    ck = _spatial_cache_key(area_name, layer_keys, region_key, admin_level)
    cached = _get_cached(ck)
    if cached is not None:
        logger.debug("spatial cache hit %s", ck)
        return cached

    reg = REGION_REGISTRY[region_key]

    if reg["status"] != "active":
        active_list = ", ".join(
            v["display_name"] for v in REGION_REGISTRY.values() if v["status"] == "active"
        )
        return {
            "error": (
                f"{reg['display_name']} zonal shapefile is not active yet. "
                f"Active regions: {active_list}."
            )
        }

    if visualize:
        logger.debug("visualize=True ignored (API mode)")

    try:
        # This will raise FileNotFoundError if shapefile doesn't exist
        validate_shapefile_for_region(region_key)
        gdf = get_gdf(region_key, reg["shapefile"])
    except FileNotFoundError as e:
        return {"error": f"Shapefile not available: {e}"}

    field = reg["adm_fields"][admin_level]
    if field not in gdf.columns:
        return {"error": f"Admin field '{field}' not in shapefile columns."}

    mask = gdf[field].astype(str).str.contains(str(area_name), case=False, na=False)
    subset = gdf.loc[mask].copy()
    if subset.empty:
        return {
            "error": (
                f'No features found for "{area_name}" in {reg["display_name"]} '
                f"at admin level {admin_level}. Check spelling."
            )
        }

    area_col = "Shape_Area" if "Shape_Area" in subset.columns else None
    bbox = tuple(round(float(x), 6) for x in subset.total_bounds)

    result: dict[str, Any] = {
        "area": area_name,
        "region": region_key,
        "region_display": reg["display_name"],
        "admin_level": admin_level,
        "feature_count": int(len(subset)),
        "bbox": bbox,
        "layers": {},
        "source": "shapefile_zonal",
    }

    for layer_key in layer_keys:
        col = reg["layers"].get(layer_key)
        if not col:
            result["layers"][layer_key] = {
                "error": f'Layer "{layer_key}" not configured for {reg["display_name"]}',
            }
            continue
        if col not in subset.columns:
            result["layers"][layer_key] = {
                "error": f'Column "{col}" missing in shapefile for layer "{layer_key}"',
            }
            continue

        try:
            vals = pd.to_numeric(subset[col], errors="coerce")
            if area_col:
                w = pd.to_numeric(subset[area_col], errors="coerce")
                agg_mean = _weighted_mean(vals, w)
            else:
                agg_mean = float(vals.mean()) if vals.notna().any() else float("nan")

            if agg_mean != agg_mean:  # NaN
                result["layers"][layer_key] = {"error": "No valid numeric values"}
                continue

            agg_min = float(vals.min())
            agg_max = float(vals.max())
            n_valid = int(vals.notna().sum())

            if layer_key not in LAYER_CLASSIFY:
                result["layers"][layer_key] = {"error": f"No classifier for {layer_key}"}
                continue

            score, label, color = LAYER_CLASSIFY[layer_key](agg_mean)
            desc = LAYER_DESCRIBE.get(layer_key, {}).get(score, "")

            result["layers"][layer_key] = {
                "mean": round(agg_mean, 3),
                "min": agg_min,
                "max": agg_max,
                "pixel_count": n_valid,
                "score": score,
                "label": label,
                "color": color,
                "description": desc,
            }
            logger.info("[%s] %s mean=%.3f → %s", layer_key, col, agg_mean, label)
        except Exception as e:
            result["layers"][layer_key] = {"error": str(e)}
            logger.warning("[%s] ERROR: %s", layer_key, e)

    _set_cached(ck, result)
    return result
