"""
Entry point. Run inside docker via:
    docker compose run --rm zonal_stats_app

Or directly, overriding any path on the command line, e.g.:
    python -m src.main --data-root /mnt/other_drive/rangeland_data \
                        --shapefile /mnt/other_drive/rangeland_data/woreda_shp_file/woreda.shp \
                        --indicator ndvi
"""
import argparse
import logging
import os
import sys
from pathlib import Path

from .config import load_config
from .database import (
    get_engine,
    wait_for_db,
    is_file_processed,
    mark_file_processed,
    upsert_zonal_stats,
    upsert_landcover_stats,
)
from .raster_utils import parse_date_from_filename
from .zonal_stats import ZonalStatsProcessor

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("zonal_stats_app")


def parse_cli_args() -> dict:
    parser = argparse.ArgumentParser(
        description="Compute zonal statistics for rangeland indicator rasters "
        "and store them in PostgreSQL, grouped by region/zone/woreda and date."
    )
    parser.add_argument("--data-root", help="Root folder containing the indicator subfolders")
    parser.add_argument("--shapefile", help="Path to the woreda shapefile (.shp)")
    parser.add_argument("--indicators-config", help="Path to indicators.yaml")
    parser.add_argument("--indicator", help="Process only this single indicator (name or folder)")
    parser.add_argument("--force", action="store_true", help="Reprocess files even if already in the database")
    return vars(parser.parse_args())


def list_raster_files(folder: Path):
    if not folder.exists():
        logger.warning(f"Folder does not exist, skipping: {folder}")
        return []
    return sorted(p for p in folder.glob("*.tif"))


def main() -> None:
    cli_args = parse_cli_args()
    cfg = load_config(cli_args)

    logger.info(f"Data root dir:     {cfg.data_root_dir}")
    logger.info(f"Shapefile path:    {cfg.shapefile_path}")
    logger.info(f"Indicators config: {cfg.indicators_config_path}")
    logger.info(f"Indicators to run: {[i.name for i in cfg.indicators]}")

    if not cfg.indicators:
        logger.error("No indicators selected/found. Check indicators.yaml and --indicator filter.")
        sys.exit(1)

    if not cfg.shapefile_path.exists():
        logger.error(f"Shapefile not found at {cfg.shapefile_path}")
        sys.exit(1)

    engine = get_engine(cfg.db_url)
    wait_for_db(engine)

    processor = ZonalStatsProcessor(
        cfg.shapefile_path, cfg.adm1_field, cfg.adm2_field, cfg.adm3_field
    )

    totals = {"processed": 0, "skipped": 0, "failed": 0}

    for indicator in cfg.indicators:
        folder = cfg.data_root_dir / indicator.folder
        files = list_raster_files(folder)
        logger.info(f"[{indicator.name}] found {len(files)} raster file(s) in {folder}")

        for file_path in files:
            # Composite rasters such as SW_Water_v1.tif have no date in their
            # filename. They are annual 2025 products, so ingest them using
            # the explicit configurable annual observation date.
            obs_date = parse_date_from_filename(file_path.name) or cfg.default_obs_date

            file_key = str(file_path)
            file_mtime = file_path.stat().st_mtime

            if not cfg.force_reprocess and is_file_processed(engine, indicator.name, file_key, file_mtime):
                totals["skipped"] += 1
                continue

            try:
                if indicator.type == "categorical":
                    rows = processor.compute_categorical(file_path)
                    records = [
                        {"indicator": indicator.name, "obs_date": obs_date, "source_file": file_path.name, **row}
                        for row in rows
                    ]
                    upsert_landcover_stats(engine, records)
                else:
                    rows = processor.compute_continuous(file_path)
                    records = [
                        {"indicator": indicator.name, "obs_date": obs_date, "source_file": file_path.name, **row}
                        for row in rows
                    ]
                    upsert_zonal_stats(engine, records)

                mark_file_processed(engine, indicator.name, file_key, file_mtime)
                totals["processed"] += 1
                logger.info(
                    f"[{indicator.name}] processed {file_path.name} ({obs_date}) -> {len(rows)} admin-unit rows"
                )

            except Exception as exc:
                totals["failed"] += 1
                logger.exception(f"[{indicator.name}] failed to process {file_path}: {exc}")

    logger.info(
        f"Done. processed={totals['processed']} skipped_already_done={totals['skipped']} failed={totals['failed']}"
    )


if __name__ == "__main__":
    main()
