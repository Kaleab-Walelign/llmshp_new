-- =============================================================================
-- Schema for rangeland zonal statistics
-- Automatically executed once, the first time the postgres container creates
-- its data volume (standard postgres docker-entrypoint-initdb.d behavior).
-- =============================================================================

-- Continuous indicators (ndvi, rainfall, temperature, biomass, soil ph, ...)
CREATE TABLE IF NOT EXISTS zonal_statistics (
    id            BIGSERIAL PRIMARY KEY,
    indicator     VARCHAR(100)  NOT NULL,
    obs_date      DATE          NOT NULL,
    region        VARCHAR(150)  NOT NULL,   -- ADM1_EN
    zone          VARCHAR(150)  NOT NULL,   -- ADM2_EN
    woreda        VARCHAR(150)  NOT NULL,   -- ADM3_EN
    mean_value    DOUBLE PRECISION,
    min_value     DOUBLE PRECISION,
    max_value     DOUBLE PRECISION,
    std_value     DOUBLE PRECISION,
    sum_value     DOUBLE PRECISION,
    median_value  DOUBLE PRECISION,
    pixel_count   INTEGER,
    source_file   VARCHAR(500)  NOT NULL,
    created_at    TIMESTAMP     NOT NULL DEFAULT now(),
    CONSTRAINT uq_zonal_stat UNIQUE (indicator, obs_date, region, zone, woreda)
);

CREATE INDEX IF NOT EXISTS idx_zonal_indicator   ON zonal_statistics (indicator);
CREATE INDEX IF NOT EXISTS idx_zonal_date        ON zonal_statistics (obs_date);
CREATE INDEX IF NOT EXISTS idx_zonal_woreda      ON zonal_statistics (woreda);
CREATE INDEX IF NOT EXISTS idx_zonal_region_zone ON zonal_statistics (region, zone);

-- Categorical indicators (e.g. land use / land cover) get pixel counts per class
-- instead of mean/min/max, since classes are not numerically meaningful.
CREATE TABLE IF NOT EXISTS zonal_landcover_statistics (
    id            BIGSERIAL PRIMARY KEY,
    indicator     VARCHAR(100)  NOT NULL,
    obs_date      DATE          NOT NULL,
    region        VARCHAR(150)  NOT NULL,
    zone          VARCHAR(150)  NOT NULL,
    woreda        VARCHAR(150)  NOT NULL,
    class_value   INTEGER       NOT NULL,
    pixel_count   INTEGER       NOT NULL,
    percentage    DOUBLE PRECISION,
    source_file   VARCHAR(500)  NOT NULL,
    created_at    TIMESTAMP     NOT NULL DEFAULT now(),
    CONSTRAINT uq_zonal_landcover UNIQUE (indicator, obs_date, region, zone, woreda, class_value)
);

CREATE INDEX IF NOT EXISTS idx_lc_indicator ON zonal_landcover_statistics (indicator);
CREATE INDEX IF NOT EXISTS idx_lc_date      ON zonal_landcover_statistics (obs_date);

-- Keeps track of which raster files have already been processed, so re-running
-- the script (e.g. after new monthly data is added) only processes new files.
CREATE TABLE IF NOT EXISTS processed_files (
    id            SERIAL PRIMARY KEY,
    indicator     VARCHAR(100) NOT NULL,
    file_path     VARCHAR(700) NOT NULL,
    file_mtime    DOUBLE PRECISION NOT NULL,
    processed_at  TIMESTAMP NOT NULL DEFAULT now(),
    UNIQUE (indicator, file_path)
);
