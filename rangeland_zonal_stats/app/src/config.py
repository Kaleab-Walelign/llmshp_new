"""
All configurable values for the app live here. Nothing about file locations
is hardcoded elsewhere in the codebase - everything flows through AppConfig.

Resolution order for every setting: CLI argument > environment variable > default.
"""
import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import List, Optional

import yaml


@dataclass
class IndicatorConfig:
    folder: str
    name: str
    type: str = "continuous"  # "continuous" or "categorical"


@dataclass
class AppConfig:
    data_root_dir: Path
    shapefile_path: Path
    indicators_config_path: Path

    adm1_field: str
    adm2_field: str
    adm3_field: str

    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str

    force_reprocess: bool
    default_obs_date: date

    indicators: List[IndicatorConfig] = field(default_factory=list)

    @property
    def db_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


def _env_bool(name: str, default: bool = False) -> bool:
    val = os.environ.get(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "y")


def load_indicators(path: Path) -> List[IndicatorConfig]:
    with open(path, "r") as f:
        raw = yaml.safe_load(f) or {}
    items = raw.get("indicators", [])
    indicators = []
    for item in items:
        indicators.append(
            IndicatorConfig(
                folder=item["folder"],
                name=item.get("name", item["folder"]),
                type=item.get("type", "continuous"),
            )
        )
    return indicators


def load_config(cli_args: Optional[dict] = None) -> AppConfig:
    cli_args = cli_args or {}

    data_root_dir = Path(
        cli_args.get("data_root") or os.environ.get("DATA_ROOT_DIR", "/data")
    ).resolve()

    default_shapefile = data_root_dir / "woreda_shp_file" / "woreda.shp"
    shapefile_path = Path(
        cli_args.get("shapefile")
        or os.environ.get("SHAPEFILE_PATH", str(default_shapefile))
    )

    indicators_config_path = Path(
        cli_args.get("indicators_config")
        or os.environ.get("INDICATORS_CONFIG_PATH", "/app/config/indicators.yaml")
    )

    cfg = AppConfig(
        data_root_dir=data_root_dir,
        shapefile_path=shapefile_path,
        indicators_config_path=indicators_config_path,
        adm1_field=os.environ.get("ADM1_FIELD", "ADM1_EN"),
        adm2_field=os.environ.get("ADM2_FIELD", "ADM2_EN"),
        adm3_field=os.environ.get("ADM3_FIELD", "ADM3_EN"),
        db_host=os.environ.get("POSTGRES_HOST", "localhost"),
        db_port=int(os.environ.get("POSTGRES_PORT", "5432")),
        db_name=os.environ.get("POSTGRES_DB", "rangeland_db"),
        db_user=os.environ.get("POSTGRES_USER", "rangeland_user"),
        db_password=os.environ.get("POSTGRES_PASSWORD", "rangeland_pass"),
        force_reprocess=cli_args.get("force") or _env_bool("FORCE_REPROCESS", False),
        default_obs_date=date.fromisoformat(os.environ.get("DEFAULT_OBS_DATE", "2025-01-01")),
    )

    cfg.indicators = load_indicators(indicators_config_path)

    only = cli_args.get("indicator")
    if only:
        cfg.indicators = [
            i for i in cfg.indicators if i.name == only or i.folder == only
        ]

    return cfg
