"""
Filenames in the data folders aren't all the same shape:
    20250101.tif  -> a specific day
    202501.tif    -> a year + month
    2025.tif      -> a whole year (e.g. rangelandhealth_weighted_timeseries/2025.tif)

parse_date_from_filename() handles all three by finding the longest run of
digits in the filename and interpreting it based on its length. Missing
month/day default to 1 (January 1st) so the date is still sortable and
comparable across indicators.
"""
import re
from datetime import date
from pathlib import Path
from typing import Optional


def parse_date_from_filename(filename: str) -> Optional[date]:
    stem = Path(filename).stem
    digit_runs = re.findall(r"\d+", stem)
    if not digit_runs:
        return None

    digits = max(digit_runs, key=len)

    try:
        if len(digits) == 8:   # YYYYMMDD
            return date(int(digits[0:4]), int(digits[4:6]), int(digits[6:8]))
        if len(digits) == 6:   # YYYYMM
            return date(int(digits[0:4]), int(digits[4:6]), 1)
        if len(digits) == 4:   # YYYY
            return date(int(digits[0:4]), 1, 1)
    except ValueError:
        return None

    return None
