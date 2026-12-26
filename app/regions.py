"""Region registry: one (or more) zonal-stats shapefile per region.

Add a new region by copying the `afar` block and setting `shapefile`, `layers` column map,
and `adm_fields` to match that shapefile's attribute names.
"""

from __future__ import annotations

from pathlib import Path

from app.config import DEFAULT_AFAR_SHP

# layer_key → attribute column in the Afar zonal shapefile
AFAR_LAYER_COLUMNS: dict[str, str] = {
    "rangeland": "rangeland_",
    "biomass": "agb_mean",
    "ndvi": "ndvi_mean",
    "rainfall": "rainfall_m",
    "climate": "climate_me",
    "vegetation": "veg_mean",
    "soil": "soil_mean",
    "soil_bulk": "bulk_densi",
    "soil_moisture": "soil_moist",
    "soil_ph": "soil_ph_me",
    "soil_carbon": "soil_organ",
    "temperature": "temprature",
    "water": "water_mean",
    "livestock": "live_mean",
    "slope": "slope_mean",
}

REGION_REGISTRY: dict[str, dict] = {
    "afar": {
        "display_name": "Afar",
        "status": "active",
        "shapefile": str(DEFAULT_AFAR_SHP),
        "adm_fields": {
            "woreda": "ADM3_EN",
            "zone": "ADM2_EN",
            "region": "ADM1_EN",
        },
        # Same keys as NRMS API; values = shapefile column names
        "layers": dict(AFAR_LAYER_COLUMNS),
    },
    # Example: add Dire Dawa when you have a second shapefile
    # "diredawa": {
    #     "display_name": "Dire Dawa",
    #     "status": "planned",
    #     "shapefile": "/path/to/diredawa_woredas_zonal_stats.shp",
    #     "adm_fields": {"woreda": "ADM3_EN", "zone": "ADM2_EN", "region": "ADM1_EN"},
    #     "layers": { ... column map ... },
    # },
}

REGION_ALIASES: dict[str, str] = {
    'afar': 'afar',
    'afar region': 'afar',
    'afar state': 'afar',

    'afar dubti': 'dubti',
    'afar elidar': 'elidar',
    'afar asayita': 'asayita',
    'afar afambo': 'afambo',
    'afar mile': 'mile',
    'afar chifra': 'chifra',
    'afar dubti town': 'dubti town',
    'afar kori': 'kori',
    'afar adar': 'adar',
    'afar gerani': 'gerani',
    'afar asayita town': 'asayita town',
    'afar samera logiya town': 'samera logiya town',
    'afar erebti': 'erebti',
    'afar kunneba': 'kunneba',
    'afar abaala': 'abaala',
    'afar megale': 'megale',
    'afar berahile': 'berahile',
    'afar dalol': 'dalol',
    'afar afdera': 'afdera',
    'afar bidu': 'bidu',
    'afar abaala town': 'abaala town',
    'afar amibara': 'amibara',
    'afar awash': 'awash',
    'afar gewane': 'gewane',
    'afar dulecha': 'dulecha',
    'afar gelalu': 'gelalu',
    'afar arguba': 'arguba',
    'afar hanruka': 'hanruka',
    'afar awash town': 'awash town',
    'afar awra': 'awra',
    'afar awra (af)': 'awra',
    'afar euwa': 'euwa',
    'afar teru': 'teru',
    'afar yalo': 'yalo',
    'afar gulina': 'gulina',
    'afar telalek': 'telalek',
    'afar samurobi': 'samurobi',
    'afar dawe': 'dawe',
    'afar dalefage': 'dalefage',
    'afar hadelela': 'hadelela',
        'afar awsi': 'awsi',
    'afar awsi zone 1': 'awsi',
    'afar awsi /zone 1': 'awsi',
    'afar awsi zone1': 'awsi',
    'afar awsi / zone 1': 'awsi',

    'afar kilbati': 'kilbati',
    'afar kilbati zone 2': 'kilbati',
    'afar kilbati /zone2': 'kilbati',
    'afar kilbati zone2': 'kilbati',
    'afar kilbati / zone 2': 'kilbati',

    'afar gabi': 'gabi',
    'afar gabi zone 3': 'gabi',
    'afar gabi /zone 3': 'gabi',
    'afar gabi zone3': 'gabi',
    'afar gabi / zone 3': 'gabi',

    'afar fanti': 'fanti',
    'afar fanti zone 4': 'fanti',
    'afar fanti /zone 4': 'fanti',
    'afar fanti zone4': 'fanti',
    'afar fanti / zone 4': 'fanti',

    'afar hari': 'hari',
    'afar hari zone 5': 'hari',
    'afar hari /zone 5': 'hari',
    'afar hari zone5': 'hari',
    'afar hari / zone 5': 'hari',
}


def detect_region(text: str) -> str:
    t = text.lower()
    for alias, rkey in sorted(REGION_ALIASES.items(), key=lambda x: -len(x[0])):
        if alias in t:
            return rkey
    return "afar"


def validate_shapefile_for_region(region_key: str) -> None:
    """Validate that the shapefile for a region exists. Raises FileNotFoundError if not found."""
    if region_key not in REGION_REGISTRY:
        raise FileNotFoundError(f"Region '{region_key}' not found in REGION_REGISTRY")
    
    reg = REGION_REGISTRY[region_key]
    if reg["status"] != "active":
        raise FileNotFoundError(f"Region '{region_key}' is not active")
    
    p = Path(reg["shapefile"])
    if not p.is_file():
        raise FileNotFoundError(
            f"Region '{region_key}': shapefile not found: {p}. "
            "Set AFAR_ZONAL_SHP in .env or update REGION_REGISTRY."
        )


def _validate_shapefiles() -> None:
    for key, reg in REGION_REGISTRY.items():
        if reg["status"] != "active":
            continue
        p = Path(reg["shapefile"])
        if not p.is_file():
            # Don't raise on import - shapefile is only needed for shapefile-based tools
            # Database-backed tools don't need it
            pass


# _validate_shapefiles()  # Skip validation on import - database tools work without shapefile

ACTIVE_REGIONS = [
    v["display_name"] for v in REGION_REGISTRY.values() if v["status"] == "active"
]
PLANNED_REGIONS = [
    v["display_name"] for v in REGION_REGISTRY.values() if v["status"] == "planned"
]
