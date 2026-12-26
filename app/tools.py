"""Data tools for the local Ollama-powered assistant."""

from __future__ import annotations

from datetime import date
from typing import Any

from app.context import build_ai_context
from app.detection import detect_layers
from app.regions import REGION_REGISTRY, detect_region
from app.spatial import run_spatial_analysis
from app.database import (
    fetch_latest_continuous_stats,
    fetch_continuous_stats_by_date,
    fetch_latest_categorical_stats,
    fetch_categorical_stats_by_date,
    fetch_available_indicators,
    fetch_available_dates,
    fetch_admin_units,
    aggregate_stats_for_area,
    aggregate_categorical_for_area,
)


# Map shapefile layer keys to database indicator names
LAYER_TO_INDICATOR = {
    "rangeland": "rangeland_health",
    "biomass": "biomass",
    "ndvi": "ndvi",
    "rainfall": "rainfall",
    "climate": "climate",
    "vegetation": "vegetation",
    "soil": "soil",
    "soil_bulk": "soil_bulk_density",
    "soil_moisture": "soil_moisture",
    "soil_ph": "soil_ph",
    "soil_carbon": "soil_organic_carbon",
    "temperature": "temperature",
    "water": "water",
    "livestock": "livestock",
    "slope": "slope",
    "encroachment": "prosopis_encroachment",
    "lulc": "lulc",
}

# Categorical indicators (land cover type)
CATEGORICAL_INDICATORS = {"lulc", "land_cover"}


def _indicator_for_layer(layer_key: str) -> str:
    """Map layer key to database indicator name."""
    return LAYER_TO_INDICATOR.get(layer_key, layer_key)


def _is_categorical(layer_key: str) -> bool:
    return layer_key in CATEGORICAL_INDICATORS


def _has_database_data(result: dict[str, Any]) -> bool:
    """Return whether at least one requested database layer has a value."""
    return any(
        isinstance(layer, dict) and "error" not in layer
        for layer in result.get("layers", {}).values()
    )


def _use_database(value: bool | str) -> bool:
    """Interpret LLM-provided booleans safely, including JSON-like strings."""
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes"}
    return bool(value)


def _run_db_analysis(
    area_name: str,
    layer_keys: list[str],
    admin_level: str,
    obs_date: date | None = None,
    region: str | None = None,
    zone: str | None = None,
) -> dict[str, Any]:
    """Run analysis using database queries (time-series capable)."""
    # Normalize area name for case-insensitive matching (capitalize each word)
    area_name = " ".join(word.capitalize() for word in area_name.split())
    
    result: dict[str, Any] = {
        "area": area_name,
        "admin_level": admin_level,
        "layers": {},
        "source": "database",
        "obs_date": str(obs_date) if obs_date else "latest",
    }
    
    for layer_key in layer_keys:
        indicator = _indicator_for_layer(layer_key)
        is_cat = _is_categorical(layer_key)
        
        try:
            if is_cat:
                agg = aggregate_categorical_for_area(indicator, admin_level, area_name, obs_date)
                if not agg:
                    result["layers"][layer_key] = {"error": "No data found in database"}
                    continue
                
                total_pixels = sum(r["pixel_count"] for r in agg)
                result["layers"][layer_key] = {
                    "classes": agg,
                    "total_pixels": total_pixels,
                    "indicator": indicator,
                    "obs_date": str(obs_date) if obs_date else "latest",
                }
            else:
                agg = aggregate_stats_for_area(indicator, admin_level, area_name, obs_date)
                if agg is None or agg.get("mean_value") is None:
                    result["layers"][layer_key] = {"error": "No data found in database"}
                    continue
                
                mean_val = float(agg["mean_value"])
                from app.layers import LAYER_CLASSIFY, LAYER_DESCRIBE
                classify_fn = LAYER_CLASSIFY.get(layer_key)
                if classify_fn:
                    score, label, color = classify_fn(mean_val)
                    desc = LAYER_DESCRIBE.get(layer_key, {}).get(score, "")
                else:
                    score, label, color, desc = None, "Unknown", "", ""
                
                result["layers"][layer_key] = {
                    "mean": round(mean_val, 3),
                    "min": float(agg["min_value"]) if agg["min_value"] is not None else None,
                    "max": float(agg["max_value"]) if agg["max_value"] is not None else None,
                    "std": float(agg["std_value"]) if agg["std_value"] is not None else None,
                    "sum": float(agg["sum_value"]) if agg["sum_value"] is not None else None,
                    "median": float(agg["median_value"]) if agg["median_value"] is not None else None,
                    "pixel_count": int(agg["pixel_count"]) if agg["pixel_count"] is not None else 0,
                    "score": score,
                    "label": label,
                    "color": color,
                    "description": desc,
                    "indicator": indicator,
                    "obs_date": str(obs_date) if obs_date else "latest",
                }
        except Exception as e:
            result["layers"][layer_key] = {"error": str(e)}
    
    return result


def get_woreda_report(
    woreda_name: str,
    layers: str = "summary",
    region: str = "auto",
    use_database: bool = False,
    obs_date: str | None = None,
) -> dict:
    if _use_database(use_database):
        rk = region if region in REGION_REGISTRY else detect_region(woreda_name + " " + layers)
        reg = REGION_REGISTRY[rk]
        lkeys = detect_layers(layers, rk)
        explicit = [l.strip() for l in layers.split(",") if l.strip() in reg["layers"]]
        if explicit:
            lkeys = explicit
        if not lkeys:
            lkeys = ["rangeland", "climate", "vegetation"]
        
        parsed_date = date.fromisoformat(obs_date) if obs_date else None
        # South West data can contain multiple ADM1 regions. Let the database
        # resolve the woreda instead of incorrectly forcing the legacy region.
        result = _run_db_analysis(woreda_name, lkeys, "woreda", parsed_date)
        if _has_database_data(result):
            result["ai_context"] = build_ai_context(result)
            result["region"] = rk
            result["region_display"] = reg["display_name"]
            return result

        # A database deployment may have only some dates/areas loaded. Never
        # let that hide a valid local shapefile snapshot.
        snapshot = run_spatial_analysis(woreda_name, lkeys, rk, "woreda")
        snapshot["requested_observation_date"] = obs_date or "latest"
        snapshot["data_notice"] = (
            "No matching database observation was found; this is the available "
            "shapefile snapshot and is not a verified value for the requested date."
        )
        if "error" not in snapshot:
            snapshot["ai_context"] = build_ai_context(snapshot) + "\n\nNOTE: " + snapshot["data_notice"]
        return snapshot
    
    rk = region if region in REGION_REGISTRY else detect_region(woreda_name + " " + layers)
    reg = REGION_REGISTRY[rk]
    lkeys = detect_layers(layers, rk)
    explicit = [l.strip() for l in layers.split(",") if l.strip() in reg["layers"]]
    if explicit:
        lkeys = explicit
    if not lkeys:
        lkeys = ["rangeland", "climate", "vegetation"]
    result = run_spatial_analysis(woreda_name, lkeys, rk, "woreda")
    if "error" not in result:
        result["ai_context"] = build_ai_context(result)
    return result


def get_zone_report(
    zone_name: str,
    layers: str = "summary",
    region: str = "auto",
    use_database: bool = False,
    obs_date: str | None = None,
) -> dict:
    if _use_database(use_database):
        rk = region if region in REGION_REGISTRY else detect_region(zone_name + " " + layers)
        reg = REGION_REGISTRY[rk]
        lkeys = detect_layers(layers, rk)
        explicit = [l.strip() for l in layers.split(",") if l.strip() in reg["layers"]]
        if explicit:
            lkeys = explicit
        
        parsed_date = date.fromisoformat(obs_date) if obs_date else None
        result = _run_db_analysis(zone_name, lkeys, "zone", parsed_date, reg["display_name"])
        if "error" not in result:
            result["ai_context"] = build_ai_context(result)
        result["region"] = rk
        result["region_display"] = reg["display_name"]
        return result
    
    rk = region if region in REGION_REGISTRY else detect_region(zone_name + " " + layers)
    reg = REGION_REGISTRY[rk]
    lkeys = detect_layers(layers, rk)
    explicit = [l.strip() for l in layers.split(",") if l.strip() in reg["layers"]]
    if explicit:
        lkeys = explicit
    result = run_spatial_analysis(zone_name, lkeys, rk, "zone")
    if "error" not in result:
        result["ai_context"] = build_ai_context(result)
    return result


def get_region_report(
    region_name: str = "Afar",
    layers: str = "summary",
    use_database: bool = False,
    obs_date: str | None = None,
) -> dict:
    if _use_database(use_database):
        rk = detect_region(region_name)
        reg = REGION_REGISTRY[rk]
        lkeys = detect_layers(layers, rk)
        
        parsed_date = date.fromisoformat(obs_date) if obs_date else None
        result = _run_db_analysis(reg["display_name"], lkeys, "region", parsed_date)
        if "error" not in result:
            result["ai_context"] = build_ai_context(result)
        result["region"] = rk
        result["region_display"] = reg["display_name"]
        return result
    
    rk = detect_region(region_name)
    reg = REGION_REGISTRY[rk]
    lkeys = detect_layers(layers, rk)
    result = run_spatial_analysis(reg["display_name"], lkeys, rk, "region")
    if "error" not in result:
        result["ai_context"] = build_ai_context(result)
    return result


def compare_woredas(
    woreda_names: str,
    layer: str = "rangeland",
    region: str = "auto",
    use_database: bool = False,
    obs_date: str | None = None,
) -> dict:
    names = [n.strip() for n in woreda_names.split(",") if n.strip()]
    
    if _use_database(use_database):
        rk = region if region in REGION_REGISTRY else detect_region(woreda_names + " " + layer)
        reg = REGION_REGISTRY[rk]
        lk = layer.strip() if layer.strip() in reg["layers"] else "rangeland"
        
        parsed_date = date.fromisoformat(obs_date) if obs_date else None
        comp: dict = {"layer": lk, "region": rk, "woredas": {}, "obs_date": str(parsed_date) if parsed_date else "latest"}
        
        for name in names:
            # Normalize area name for case-insensitive matching (capitalize each word)
            normalized_name = " ".join(word.capitalize() for word in name.split())
            agg = aggregate_stats_for_area(_indicator_for_layer(lk), "woreda", normalized_name, parsed_date)
            comp["woredas"][name] = agg if agg else {"error": "No data"}
        
        lines = [f'COMPARISON — {lk.upper()} | {reg["display_name"]} (date: {comp["obs_date"]})', ""]
        for name, d in sorted(
            comp["woredas"].items(),
            key=lambda x: x[1].get("mean_value", 0) if isinstance(x[1], dict) else 0,
        ):
            if isinstance(d, dict) and "mean_value" in d:
                from app.layers import LAYER_CLASSIFY, LAYER_DESCRIBE
                classify_fn = LAYER_CLASSIFY.get(lk)
                if classify_fn:
                    score, label, color = classify_fn(float(d["mean_value"]))
                    desc = LAYER_DESCRIBE.get(lk, {}).get(score, "")
                else:
                    label, desc = "Unknown", ""
                lines.append(f'  {name}: {d["mean_value"]:.3f} → {label} — {desc}')
            else:
                lines.append(f"  {name}: {d}")
        comp["ai_context"] = "\n".join(lines)
        return comp
    
    rk = region if region in REGION_REGISTRY else detect_region(woreda_names + " " + layer)
    reg = REGION_REGISTRY[rk]
    lk = layer.strip() if layer.strip() in reg["layers"] else "rangeland"
    comp: dict = {"layer": lk, "region": rk, "woredas": {}}
    for name in names:
        r = run_spatial_analysis(name, [lk], rk, "woreda")
        comp["woredas"][name] = r["layers"].get(lk, r.get("error", "No data"))
    lines = [f'COMPARISON — {lk.upper()} | {reg["display_name"]}', ""]
    for name, d in sorted(
        comp["woredas"].items(),
        key=lambda x: x[1].get("mean", 0) if isinstance(x[1], dict) else 0,
    ):
        if isinstance(d, dict) and "mean" in d:
            lines.append(f'  {name}: {d["mean"]} → {d["label"]} — {d["description"]}')
        else:
            lines.append(f"  {name}: {d}")
    comp["ai_context"] = "\n".join(lines)
    return comp


# NEW: Database-specific tools for time-series queries

def get_time_series(
    indicator: str,
    area_name: str,
    admin_level: str = "woreda",
    region: str | None = None,
    zone: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 50,
) -> dict:
    # Normalize area name for case-insensitive matching (capitalize each word)
    area_name = " ".join(word.capitalize() for word in area_name.split())
    
    engine = get_db_engine()
    
    if admin_level == "woreda":
        where = "woreda = :area_name"
    elif admin_level == "zone":
        where = "zone = :area_name"
    elif admin_level == "region":
        where = "region = :area_name"
    else:
        return {"error": f"Invalid admin_level: {admin_level}"}
    
    conditions = ["indicator = :indicator", where]
    params = {"indicator": indicator, "area_name": area_name, "limit": limit}
    
    if region:
        conditions.append("region = :region")
        params["region"] = region
    if zone:
        conditions.append("zone = :zone")
        params["zone"] = zone
    if start_date:
        conditions.append("obs_date >= :start_date")
        params["start_date"] = start_date
    if end_date:
        conditions.append("obs_date <= :end_date")
        params["end_date"] = end_date
    
    where_clause = " AND ".join(conditions)
    
    query_continuous = text(f"""
        SELECT obs_date, mean_value, min_value, max_value, std_value, sum_value, median_value, pixel_count
        FROM zonal_statistics
        WHERE {where_clause}
        ORDER BY obs_date DESC
        LIMIT :limit
    """)
    
    with engine.connect() as conn:
        rows = conn.execute(query_continuous, params).fetchall()
    
    if not rows:
        query_categorical = text(f"""
            SELECT obs_date, class_value, pixel_count, percentage
            FROM zonal_landcover_statistics
            WHERE {where_clause}
            ORDER BY obs_date DESC, class_value
            LIMIT :limit
        """)
        with engine.connect() as conn:
            rows = conn.execute(query_categorical, params).fetchall()
    
    if not rows:
        return {"error": "No time series data found", "indicator": indicator, "area": area_name}
    
    data = [dict(row._mapping) for row in rows]
    for row in data:
        if "obs_date" in row and hasattr(row["obs_date"], "isoformat"):
            row["obs_date"] = row["obs_date"].isoformat()
        else:
            row["obs_date"] = str(row["obs_date"])
    
    return {
        "indicator": indicator,
        "area": area_name,
        "admin_level": admin_level,
        "count": len(data),
        "data": data,
    }


def list_indicators() -> dict:
    indicators = fetch_available_indicators()
    return {"indicators": indicators, "count": len(indicators)}


def list_dates(indicator: str) -> dict:
    dates = fetch_available_dates(indicator)
    return {"indicator": indicator, "dates": [d.isoformat() for d in dates], "count": len(dates)}


def list_admin_units(admin_level: str = "woreda", region: str | None = None, zone: str | None = None) -> dict:
    units = fetch_admin_units(admin_level, region, zone)
    return {"admin_level": admin_level, "units": units, "count": len(units)}


def generate_time_series_chart(
    indicator: str,
    area_name: str,
    admin_level: str = "woreda",
    region: str | None = None,
    zone: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict:
    """
    Generate a time series chart for an indicator at a specific admin unit.
    Returns base64 encoded PNG image.
    Only works for time-series indicators: ndvi, rainfall, soil_moisture, temperature, spei, vci.
    """
    import base64
    import io
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from datetime import datetime
    
    # Check if indicator supports time series
    TIME_SERIES_INDICATORS = {"ndvi", "rainfall", "soil_moisture", "temperature", "spei", "vci"}
    
    if indicator not in TIME_SERIES_INDICATORS:
        return {
            "error": f"Time series chart not available for '{indicator}'. "
                    f"Time series only available for: {', '.join(sorted(TIME_SERIES_INDICATORS))}. "
                    f"'{indicator}' is a static indicator (current year only)."
        }
    
    ts_data = get_time_series(indicator, area_name, admin_level, region, zone, start_date, end_date, limit=100)
    
    if "error" in ts_data:
        return {"error": ts_data["error"]}
    
    data = ts_data["data"]
    if not data:
        return {"error": "No data available for chart"}
    
    is_categorical = "class_value" in data[0]
    
    plt.figure(figsize=(10, 6))
    
    if is_categorical:
        classes = sorted(set(d["class_value"] for d in data))
        for cls in classes:
            cls_data = [d for d in data if d["class_value"] == cls]
            cls_data.sort(key=lambda x: x["obs_date"])
            x = [datetime.fromisoformat(d["obs_date"]) for d in cls_data]
            y = [d["percentage"] for d in cls_data]
            plt.plot(x, y, marker='o', label=f'Class {cls}', linewidth=2)
        plt.ylabel('Percentage (%)')
        plt.legend(title='Land Cover Class', bbox_to_anchor=(1.05, 1), loc='upper left')
    else:
        data.sort(key=lambda x: x["obs_date"])
        x = [datetime.fromisoformat(d["obs_date"]) for d in data]
        y = [d["mean_value"] for d in data]
        plt.plot(x, y, marker='o', linewidth=2, color='#2E86AB', markersize=6)
        plt.fill_between(x, y, alpha=0.1, color='#2E86AB')
        plt.ylabel(f'{indicator.replace("_", " ").title()}')
    
    plt.title(f'{indicator.replace("_", " ").title()} Time Series — {area_name} ({admin_level})')
    plt.xlabel('Date')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight')
    buffer.seek(0)
    img_base64 = base64.b64encode(buffer.read()).decode('utf-8')
    plt.close()
    
    return {
        "indicator": indicator,
        "area": area_name,
        "admin_level": admin_level,
        "chart_base64": img_base64,
        "data_points": len(data),
    }


from app.database import get_db_engine
from sqlalchemy import text
