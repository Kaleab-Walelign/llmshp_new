# Rangeland Zonal Statistics Pipeline

Two dockerized services:

1. **postgres** — stores the results.
2. **zonal_stats_app** — a Python script that reads every raster (`.tif`) file
   under your data folder, computes zonal statistics against the woreda
   shapefile (region / zone / woreda), and writes the results to Postgres.

It was built around this folder layout, but works with any folder layout you
point it at:

```
rangeland_data/
├── ndvi_timeseries/            20250101.tif, 20250211.tif, ...
├── rainfall_timeseries/        ...
├── temprature_timeseries/      ...
├── rangelandhealth_weighted_timeseries/   2025.tif   (year-only filenames work too)
├── lulc_timeseries/            ...        (land cover -> categorical stats)
└── woreda_shp_file/
    └── woreda.shp   (with ADM1_EN / ADM2_EN / ADM3_EN columns)
```

## 1. Setup (one-time)

```bash
cp .env.example .env
```

Open `.env` and set **one value**: `HOST_DATA_PATH` — the path to your
`rangeland_data` folder on your machine, e.g.

```
HOST_DATA_PATH=/run/media/kaleabwalelign/Transcend/Kal_Final/rangeland_data
```

If your data ever moves (new drive, new folder), this is the **only** line
you need to change. Nothing inside the script or Dockerfiles needs editing.

Other things in `.env` you can change if needed:
- `SHAPEFILE_SUBPATH` — where the `.shp` lives relative to `HOST_DATA_PATH`
  (default `woreda_shp_file/woreda.shp`)
- `ADM1_FIELD` / `ADM2_FIELD` / `ADM3_FIELD` — column names in the shapefile
  for region / zone / woreda (default `ADM1_EN` / `ADM2_EN` / `ADM3_EN`)
- Postgres user/password/db name/port

## 2. Build and run

```bash
docker compose up -d postgres        # start the database first
docker compose build zonal_stats_app
docker compose run --rm zonal_stats_app
```

The app processes every indicator folder listed in
`app/config/indicators.yaml`, computes stats, and exits. It is **not** a
long-running service — re-run it whenever new monthly/yearly data is added:

```bash
docker compose run --rm zonal_stats_app
```

Already-processed files are automatically skipped (tracked in the
`processed_files` table), so re-running is fast and safe — only new files
get computed. To force recomputation of everything:

```bash
docker compose run --rm zonal_stats_app python -m src.main --force
```

To process just one indicator:

```bash
docker compose run --rm zonal_stats_app python -m src.main --indicator ndvi
```

## 3. Adding / removing indicators

Edit `app/config/indicators.yaml`. Each entry maps a folder name to a name
stored in the database, and a `type`:

```yaml
indicators:
  - folder: ndvi_timeseries
    name: ndvi
    type: continuous      # mean / min / max / std / sum / median per admin unit

  - folder: lulc_timeseries
    name: lulc
    type: categorical      # pixel count per land-cover class per admin unit
```

Use `type: categorical` for land cover / land use rasters where pixel values
are class codes, not continuous measurements. Everything else should be
`continuous`. No code changes needed — just edit the YAML and re-run.

## 4. Filename date parsing

The script accepts these filename patterns automatically:
- `20250101.tif` → 2025-01-01
- `202501.tif`   → 2025-01-01 (month given, day defaults to 1)
- `2025.tif`     → 2025-01-01 (year only, e.g. rangelandhealth_weighted_timeseries)

## 5. Database schema

- `zonal_statistics` — one row per (indicator, date, region, zone, woreda)
  with `mean_value`, `min_value`, `max_value`, `std_value`, `sum_value`,
  `median_value`, `pixel_count`.
- `zonal_landcover_statistics` — one row per (indicator, date, region, zone,
  woreda, class_value) with `pixel_count` and `percentage`, for categorical
  indicators like land cover.
- `processed_files` — internal bookkeeping so re-runs skip unchanged files.

Example query — NDVI time series for one woreda:

```sql
SELECT obs_date, mean_value
FROM zonal_statistics
WHERE indicator = 'ndvi' AND woreda = 'SomeWoredaName'
ORDER BY obs_date;
```

Connect to the database from outside docker (e.g. with a BI tool):

```
host=localhost port=5433 dbname=rangeland_db user=rangeland_user password=<from .env>
```

## 6. Overriding paths without touching `.env`

Every path can also be overridden on the command line, useful for one-off
runs or testing against a different drive without editing any file:

```bash
docker compose run --rm zonal_stats_app \
  python -m src.main \
  --data-root /data/some_other_folder \
  --shapefile /data/some_other_folder/woreda_shp_file/woreda.shp \
  --indicator rainfall
```

(Remember: paths inside the container only see what's mounted via the
`volumes:` line in `docker-compose.yml` — if you point at a path outside the
mounted folder, mount that path too.)

## 7. Project layout

```
.
├── docker-compose.yml        # wires the two containers together
├── .env.example               # copy to .env and edit HOST_DATA_PATH
├── db/
│   └── init.sql                # schema, auto-applied on first postgres start
└── app/
    ├── Dockerfile
    ├── requirements.txt
    ├── config/
    │   └── indicators.yaml     # editable indicator registry
    └── src/
        ├── config.py            # loads all settings (env vars + CLI args)
        ├── raster_utils.py       # filename -> date parsing
        ├── zonal_stats.py        # the actual zonal statistics computation
        ├── database.py           # all SQL (upserts, processed-file tracking)
        └── main.py               # orchestrates everything, CLI entrypoint
```

## 8. Resetting the database

To wipe everything and start fresh:

```bash
docker compose down -v   # removes the postgres data volume too
docker compose up -d postgres
docker compose run --rm zonal_stats_app
```
