"""Database query functions for AI tools — fetch zonal statistics from PostgreSQL."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from app.config import DATABASE_URL

logger = logging.getLogger(__name__)

_engine: Engine | None = None


def get_db_engine() -> Engine:
    global _engine
    if _engine is None:
        if not DATABASE_URL:
            raise RuntimeError("DATABASE_URL not set in .env")
        _engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    return _engine


def fetch_latest_continuous_stats(
    indicator: str,
    region: str | None = None,
    zone: str | None = None,
    woreda: str | None = None,
    limit: int = 1000,
) -> list[dict[str, Any]]:
    """Fetch latest continuous zonal statistics for an indicator."""
    engine = get_db_engine()
    
    conditions = ["indicator = :indicator"]
    params = {"indicator": indicator, "limit": limit}
    
    if region:
        conditions.append("region = :region")
        params["region"] = region
    if zone:
        conditions.append("zone = :zone")
        params["zone"] = zone
    if woreda:
        conditions.append("woreda = :woreda")
        params["woreda"] = woreda
    
    where_clause = " AND ".join(conditions)
    
    # Get latest obs_date per admin unit
    query = text(f"""
        SELECT DISTINCT ON (region, zone, woreda)
            indicator, obs_date, region, zone, woreda,
            mean_value, min_value, max_value, std_value, sum_value, median_value,
            pixel_count, source_file
        FROM zonal_statistics
        WHERE {where_clause}
        ORDER BY region, zone, woreda, obs_date DESC
        LIMIT :limit
    """)
    
    with engine.connect() as conn:
        rows = conn.execute(query, params).fetchall()
    
    return [dict(row._mapping) for row in rows]


def fetch_continuous_stats_by_date(
    indicator: str,
    obs_date: date,
    region: str | None = None,
    zone: str | None = None,
    woreda: str | None = None,
    limit: int = 1000,
) -> list[dict[str, Any]]:
    """Fetch continuous zonal statistics for a specific date."""
    engine = get_db_engine()
    
    conditions = ["indicator = :indicator", "obs_date = :obs_date"]
    params = {"indicator": indicator, "obs_date": obs_date, "limit": limit}
    
    if region:
        conditions.append("region = :region")
        params["region"] = region
    if zone:
        conditions.append("zone = :zone")
        params["zone"] = zone
    if woreda:
        conditions.append("woreda = :woreda")
        params["woreda"] = woreda
    
    where_clause = " AND ".join(conditions)
    
    query = text(f"""
        SELECT indicator, obs_date, region, zone, woreda,
               mean_value, min_value, max_value, std_value, sum_value, median_value,
               pixel_count, source_file
        FROM zonal_statistics
        WHERE {where_clause}
        ORDER BY region, zone, woreda
        LIMIT :limit
    """)
    
    with engine.connect() as conn:
        rows = conn.execute(query, params).fetchall()
    
    return [dict(row._mapping) for row in rows]


def fetch_latest_categorical_stats(
    indicator: str,
    region: str | None = None,
    zone: str | None = None,
    woreda: str | None = None,
    limit: int = 1000,
) -> list[dict[str, Any]]:
    """Fetch latest categorical (land cover) zonal statistics for an indicator."""
    engine = get_db_engine()
    
    conditions = ["indicator = :indicator"]
    params = {"indicator": indicator, "limit": limit}
    
    if region:
        conditions.append("region = :region")
        params["region"] = region
    if zone:
        conditions.append("zone = :zone")
        params["zone"] = zone
    if woreda:
        conditions.append("woreda = :woreda")
        params["woreda"] = woreda
    
    where_clause = " AND ".join(conditions)
    
    query = text(f"""
        SELECT DISTINCT ON (region, zone, woreda, class_value)
            indicator, obs_date, region, zone, woreda, class_value, pixel_count, percentage, source_file
        FROM zonal_landcover_statistics
        WHERE {where_clause}
        ORDER BY region, zone, woreda, class_value, obs_date DESC
        LIMIT :limit
    """)
    
    with engine.connect() as conn:
        rows = conn.execute(query, params).fetchall()
    
    return [dict(row._mapping) for row in rows]


def fetch_categorical_stats_by_date(
    indicator: str,
    obs_date: date,
    region: str | None = None,
    zone: str | None = None,
    woreda: str | None = None,
    limit: int = 1000,
) -> list[dict[str, Any]]:
    """Fetch categorical zonal statistics for a specific date."""
    engine = get_db_engine()
    
    conditions = ["indicator = :indicator", "obs_date = :obs_date"]
    params = {"indicator": indicator, "obs_date": obs_date, "limit": limit}
    
    if region:
        conditions.append("region = :region")
        params["region"] = region
    if zone:
        conditions.append("zone = :zone")
        params["zone"] = zone
    if woreda:
        conditions.append("woreda = :woreda")
        params["woreda"] = woreda
    
    where_clause = " AND ".join(conditions)
    
    query = text(f"""
        SELECT indicator, obs_date, region, zone, woreda, class_value, pixel_count, percentage, source_file
        FROM zonal_landcover_statistics
        WHERE {where_clause}
        ORDER BY region, zone, woreda, class_value
        LIMIT :limit
    """)
    
    with engine.connect() as conn:
        rows = conn.execute(query, params).fetchall()
    
    return [dict(row._mapping) for row in rows]


def fetch_available_indicators() -> list[str]:
    """Get list of unique indicators in the database."""
    engine = get_db_engine()
    query = text("SELECT DISTINCT indicator FROM zonal_statistics UNION SELECT DISTINCT indicator FROM zonal_landcover_statistics")
    with engine.connect() as conn:
        rows = conn.execute(query).fetchall()
    return [row[0] for row in rows]


def fetch_available_dates(indicator: str) -> list[date]:
    """Get available observation dates for an indicator."""
    engine = get_db_engine()
    query = text("""
        SELECT DISTINCT obs_date FROM zonal_statistics WHERE indicator = :indicator
        UNION
        SELECT DISTINCT obs_date FROM zonal_landcover_statistics WHERE indicator = :indicator
        ORDER BY obs_date DESC
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"indicator": indicator}).fetchall()
    return [row[0] for row in rows]


def fetch_admin_units(
    admin_level: str = "woreda",
    region: str | None = None,
    zone: str | None = None,
) -> list[str]:
    """Fetch unique admin unit names from the database."""
    engine = get_db_engine()
    
    if admin_level == "woreda":
        col = "woreda"
    elif admin_level == "zone":
        col = "zone"
    elif admin_level == "region":
        col = "region"
    else:
        raise ValueError(f"Invalid admin_level: {admin_level}")
    
    conditions = []
    params = {}
    
    if region:
        conditions.append("region = :region")
        params["region"] = region
    if zone:
        conditions.append("zone = :zone")
        params["zone"] = zone
    
    where_clause = " AND ".join(conditions) if conditions else "TRUE"
    
    query = text(f"""
        SELECT DISTINCT {col} FROM zonal_statistics WHERE {where_clause}
        UNION
        SELECT DISTINCT {col} FROM zonal_landcover_statistics WHERE {where_clause}
        ORDER BY {col}
    """)
    
    with engine.connect() as conn:
        rows = conn.execute(query, params).fetchall()
    return [row[0] for row in rows if row[0] is not None]


def aggregate_stats_for_area(
    indicator: str,
    admin_level: str,
    area_name: str,
    obs_date: date | None = None,
) -> dict[str, Any] | None:
    """
    Aggregate statistics for a given area (woreda/zone/region) at a specific date.
    If obs_date is None, uses the latest available date for that indicator.
    """
    engine = get_db_engine()
    
    # Determine date to use
    if obs_date is None:
        date_query = text("""
            SELECT MAX(obs_date) FROM zonal_statistics WHERE indicator = :indicator
        """)
        with engine.connect() as conn:
            obs_date = conn.execute(date_query, {"indicator": indicator}).scalar()
        if obs_date is None:
            return None
    
    # Build query based on admin level
    if admin_level == "woreda":
        where = "woreda = :area_name"
    elif admin_level == "zone":
        where = "zone = :area_name"
    elif admin_level == "region":
        where = "region = :area_name"
    else:
        raise ValueError(f"Invalid admin_level: {admin_level}")
    
    query = text(f"""
        SELECT 
            AVG(mean_value) as mean_value,
            MIN(min_value) as min_value,
            MAX(max_value) as max_value,
            AVG(std_value) as std_value,
            SUM(sum_value) as sum_value,
            AVG(median_value) as median_value,
            SUM(pixel_count) as pixel_count
        FROM zonal_statistics
        WHERE indicator = :indicator AND obs_date = :obs_date AND {where}
    """)
    
    with engine.connect() as conn:
        row = conn.execute(query, {"indicator": indicator, "obs_date": obs_date, "area_name": area_name}).fetchone()
    
    if row is None or row[0] is None:
        return None
    
    return dict(row._mapping)


def aggregate_categorical_for_area(
    indicator: str,
    admin_level: str,
    area_name: str,
    obs_date: date | None = None,
) -> list[dict[str, Any]]:
    """Aggregate categorical statistics for a given area at a specific date."""
    engine = get_db_engine()
    
    if obs_date is None:
        date_query = text("""
            SELECT MAX(obs_date) FROM zonal_landcover_statistics WHERE indicator = :indicator
        """)
        with engine.connect() as conn:
            obs_date = conn.execute(date_query, {"indicator": indicator}).scalar()
        if obs_date is None:
            return []
    
    if admin_level == "woreda":
        where = "woreda = :area_name"
    elif admin_level == "zone":
        where = "zone = :area_name"
    elif admin_level == "region":
        where = "region = :area_name"
    else:
        raise ValueError(f"Invalid admin_level: {admin_level}")
    
    query = text(f"""
        SELECT class_value, SUM(pixel_count) as pixel_count, AVG(percentage) as percentage
        FROM zonal_landcover_statistics
        WHERE indicator = :indicator AND obs_date = :obs_date AND {where}
        GROUP BY class_value
        ORDER BY class_value
    """)
    
    with engine.connect() as conn:
        rows = conn.execute(query, {"indicator": indicator, "obs_date": obs_date, "area_name": area_name}).fetchall()
    
    return [dict(row._mapping) for row in rows]