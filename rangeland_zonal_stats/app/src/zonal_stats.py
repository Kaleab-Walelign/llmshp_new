"""
Computes zonal statistics for one raster file against the woreda/zone/region
polygons. Reprojects the polygons (once per CRS, cached) rather than the
raster, since reprojecting rasters is far more expensive.
"""
import logging
from pathlib import Path
from typing import Dict, List

import geopandas as gpd
import numpy as np
import rasterio
from rasterstats import zonal_stats

logger = logging.getLogger(__name__)

CONTINUOUS_STATS = ["mean", "min", "max", "std", "sum", "median", "count"]


def _clean(value):
    """Convert numpy types / NaN / inf into plain JSON/SQL-safe values."""
    if value is None:
        return None
    try:
        if np.isnan(value) or np.isinf(value):
            return None
    except TypeError:
        pass
    return float(value)


class ZonalStatsProcessor:
    def __init__(self, shapefile_path: Path, adm1_field: str, adm2_field: str, adm3_field: str):
        self.shapefile_path = shapefile_path
        self.adm1_field = adm1_field
        self.adm2_field = adm2_field
        self.adm3_field = adm3_field

        logger.info(f"Loading shapefile: {shapefile_path}")
        self._base_gdf = gpd.read_file(shapefile_path)

        for fld in (adm1_field, adm2_field, adm3_field):
            if fld not in self._base_gdf.columns:
                raise ValueError(
                    f"Field '{fld}' not found in shapefile. "
                    f"Available columns: {list(self._base_gdf.columns)}"
                )

        self._reprojected_cache: Dict[str, gpd.GeoDataFrame] = {}

    def _gdf_for_crs(self, target_crs) -> gpd.GeoDataFrame:
        key = str(target_crs)
        if key not in self._reprojected_cache:
            self._reprojected_cache[key] = self._base_gdf.to_crs(target_crs)
        return self._reprojected_cache[key]

    def _admin_fields(self, row) -> dict:
        return {
            "region": getattr(row, self.adm1_field),
            "zone": getattr(row, self.adm2_field),
            "woreda": getattr(row, self.adm3_field),
        }

    def compute_continuous(self, raster_path: Path) -> List[dict]:
        with rasterio.open(raster_path) as src:
            crs = src.crs
            nodata = src.nodata
            band_count = src.count

        gdf = self._gdf_for_crs(crs)

        stats = zonal_stats(
            gdf,
            str(raster_path),
            stats=CONTINUOUS_STATS,
            nodata=nodata,
            band=1,
            geojson_out=False,
            all_touched=False,
        )

        if band_count > 1:
            logger.warning(
                f"{raster_path.name} has {band_count} bands - only band 1 was used"
            )

        results = []
        for row, stat in zip(gdf.itertuples(index=False), stats):
            results.append({
                **self._admin_fields(row),
                "mean_value": _clean(stat.get("mean")),
                "min_value": _clean(stat.get("min")),
                "max_value": _clean(stat.get("max")),
                "std_value": _clean(stat.get("std")),
                "sum_value": _clean(stat.get("sum")),
                "median_value": _clean(stat.get("median")),
                "pixel_count": stat.get("count"),
            })
        return results

    def compute_categorical(self, raster_path: Path) -> List[dict]:
        with rasterio.open(raster_path) as src:
            crs = src.crs
            nodata = src.nodata

        gdf = self._gdf_for_crs(crs)

        stats = zonal_stats(
            gdf,
            str(raster_path),
            categorical=True,
            nodata=nodata,
            band=1,
            geojson_out=False,
        )

        results = []
        for row, stat in zip(gdf.itertuples(index=False), stats):
            class_counts = {k: v for k, v in stat.items() if isinstance(k, (int, float))}
            total = sum(class_counts.values())
            admin = self._admin_fields(row)
            for class_value, pixel_count in class_counts.items():
                results.append({
                    **admin,
                    "class_value": int(class_value),
                    "pixel_count": int(pixel_count),
                    "percentage": (pixel_count / total * 100.0) if total else None,
                })
        return results
