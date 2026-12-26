# LLMSHP — NRMS AI from zonal shapefiles

One **shapefile per region** with columns like `veg_mean`, `ndvi_mean`, `rangeland_`, etc.  
No GeoServer WCS or local GeoTIFFs — reads rows filtered by `ADM3_EN` / `ADM2_EN` / `ADM1_EN`.

## Run locally

```bash
cd /home/kaleabwalelign/llmshp
cp .env.example .env
pip install -r requirements.txt
chmod +x run.sh
./run.sh
```

- API: http://localhost:8010/docs  
- Chat UI: http://localhost:8010/assistant  

The assistant uses your local Ollama service. The included `.env.example` is
configured for the installed `qwen3.8:27b` model; no cloud API key is used.
Change `OLLAMA_MODEL` only if you install a different model with `ollama pull`.

## Afar shapefile

Default path (override with `AFAR_ZONAL_SHP` in `.env`):

`/home/kaleabwalelign/Videos/afar_woreda_zonal/afar_woredas_zonal_stats.shp`

Column map is in `app/regions.py` (`AFAR_LAYER_COLUMNS`).

## Add another region

1. Place the new `.shp` (+ sidecars) on the server.
2. In `app/regions.py`, add a registry entry:

```python
"diredawa": {
    "display_name": "Dire Dawa",
    "status": "active",
    "shapefile": "/path/to/diredawa_woredas_zonal_stats.shp",
    "adm_fields": {"woreda": "ADM3_EN", "zone": "ADM2_EN", "region": "ADM1_EN"},
    "layers": {
        "rangeland": "rangeland_mean",  # use your column names
        "ndvi": "ndvi_mean",
        ...
    },
},
```

3. Add aliases in `REGION_ALIASES` so `detect_region()` returns the new key.
4. Call `POST /aiapi/admin/reload-shapefiles` after replacing files (clears cache).

## Why `/aiapi/chat` can feel slow

The **shapefile lookup is fast** (milliseconds once loaded). Most wait time is
local **Ollama** inference:

1. **Automatic function calling** — the model calls `get_woreda_report` (etc.), then generates a second response. That is two local inference passes.
2. **Model choice and hardware** — response time depends on `OLLAMA_MODEL`, CPU/GPU availability, and the size of the model. The default `qwen3.8:27b` is a compact CPU-friendly choice.
3. **First request after restart** — loading the `.shp` from disk used to add delay; the API now **preloads** active shapefiles on startup (`PRELOAD_SHAPEFILES=true`).
4. **Repeat questions** — identical area + layers are **cached** for `TOOL_CACHE_TTL_SECONDS` (default 300s) so the second answer skips recomputing zonal stats (the LLM step is still required).

**Fastest path for dashboards:** call **`GET /aiapi/reports/woreda`** (or `/aiapi/analyze`) directly — no LLM, sub-second after warmup.

## Docker

```bash
docker compose up -d --build
```

Docker connects to the Ollama service on the host at port `11434`. Keep the
Ollama system service running; do not start a second Ollama container.

## South West Ethiopia database ingestion

The Docker deployment includes PostgreSQL at `127.0.0.1:5433` and an
on-demand `zonal-stats` service. Set these values in `.env` before starting:

```dotenv
SWE_SHAPEFILE_DIR=/home/user/swe/shape_file
SWE_RASTER_ROOT=/opt/data/geoserver_data/swe
POSTGRES_DB=swe_rangeland
POSTGRES_USER=swe_user
POSTGRES_PASSWORD=choose-a-strong-password
POSTGRES_PORT=5433
OLLAMA_MODEL=qwen4:35b-a3b
```

Start PostgreSQL and the API, then compute the initial statistics:

```bash
docker compose up -d --build postgres llmshp-api
docker compose --profile ingest run --rm zonal-stats
```

The ingest service reads `SWE_Pastoralism.shp`; `ADM1_EN`, `ADM2_EN`, and
`ADM3_EN` are stored as region, zone, and woreda. It reads the South West
rangeland, vegetation/NDVI/biomass, soil sub-indicators, climate/rainfall/
temperature, livestock, water, and LULC rasters. Re-run the second command
when new rasters arrive; already processed files are skipped.

Nginx: proxy `/assistant` and `/aiapi/` to `127.0.0.1:8010` (same pattern as `nrms_api` on port 8000).

## Weighting

If `Shape_Area` exists, layer means are **area-weighted** across matched polygons.
