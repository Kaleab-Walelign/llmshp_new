"""
All SQL lives here. Uses upserts (INSERT ... ON CONFLICT) so re-running the
script is always safe - existing rows for the same indicator/date/admin-unit
get updated rather than duplicated.
"""
import logging
import time

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)


def get_engine(db_url: str) -> Engine:
    return create_engine(db_url, pool_pre_ping=True)


def wait_for_db(engine: Engine, retries: int = 20, delay: int = 3) -> None:
    for attempt in range(1, retries + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database connection OK")
            return
        except Exception as exc:
            logger.warning(f"Database not ready (attempt {attempt}/{retries}): {exc}")
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database after multiple retries")


def is_file_processed(engine: Engine, indicator: str, file_path: str, file_mtime: float) -> bool:
    query = text(
        """
        SELECT file_mtime FROM processed_files
        WHERE indicator = :indicator AND file_path = :file_path
        """
    )
    with engine.connect() as conn:
        row = conn.execute(query, {"indicator": indicator, "file_path": file_path}).fetchone()
    if row is None:
        return False
    return float(row[0]) == float(file_mtime)


def mark_file_processed(engine: Engine, indicator: str, file_path: str, file_mtime: float) -> None:
    query = text(
        """
        INSERT INTO processed_files (indicator, file_path, file_mtime, processed_at)
        VALUES (:indicator, :file_path, :file_mtime, now())
        ON CONFLICT (indicator, file_path)
        DO UPDATE SET file_mtime = EXCLUDED.file_mtime, processed_at = now()
        """
    )
    with engine.begin() as conn:
        conn.execute(query, {"indicator": indicator, "file_path": file_path, "file_mtime": file_mtime})


def upsert_zonal_stats(engine: Engine, records: list) -> None:
    if not records:
        return
    query = text(
        """
        INSERT INTO zonal_statistics
            (indicator, obs_date, region, zone, woreda,
             mean_value, min_value, max_value, std_value, sum_value, median_value,
             pixel_count, source_file)
        VALUES
            (:indicator, :obs_date, :region, :zone, :woreda,
             :mean_value, :min_value, :max_value, :std_value, :sum_value, :median_value,
             :pixel_count, :source_file)
        ON CONFLICT (indicator, obs_date, region, zone, woreda)
        DO UPDATE SET
            mean_value   = EXCLUDED.mean_value,
            min_value    = EXCLUDED.min_value,
            max_value    = EXCLUDED.max_value,
            std_value    = EXCLUDED.std_value,
            sum_value    = EXCLUDED.sum_value,
            median_value = EXCLUDED.median_value,
            pixel_count  = EXCLUDED.pixel_count,
            source_file  = EXCLUDED.source_file,
            created_at   = now()
        """
    )
    with engine.begin() as conn:
        conn.execute(query, records)


def upsert_landcover_stats(engine: Engine, records: list) -> None:
    if not records:
        return
    query = text(
        """
        INSERT INTO zonal_landcover_statistics
            (indicator, obs_date, region, zone, woreda, class_value, pixel_count, percentage, source_file)
        VALUES
            (:indicator, :obs_date, :region, :zone, :woreda, :class_value, :pixel_count, :percentage, :source_file)
        ON CONFLICT (indicator, obs_date, region, zone, woreda, class_value)
        DO UPDATE SET
            pixel_count = EXCLUDED.pixel_count,
            percentage  = EXCLUDED.percentage,
            source_file = EXCLUDED.source_file,
            created_at  = now()
        """
    )
    with engine.begin() as conn:
        conn.execute(query, records)
