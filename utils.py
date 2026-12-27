from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd


PARIS_TZ = ZoneInfo("Europe/Paris")


def now_paris() -> datetime:
    """Return current datetime in Europe/Paris timezone (naive)."""
    return datetime.now(PARIS_TZ).replace(tzinfo=None)


def to_paris(series_or_ts):
    """Convert a pandas Series/Timestamp from UTC to Europe/Paris.

    Naive inputs are assumed to be UTC. Returns a tz-naive value in Paris time
    so that downstream `.dt.strftime` keeps working unchanged.
    """
    if isinstance(series_or_ts, pd.Series):
        s = pd.to_datetime(series_or_ts, errors="coerce")
        try:
            if s.dt.tz is None:
                s = s.dt.tz_localize("UTC")
            return s.dt.tz_convert(PARIS_TZ).dt.tz_localize(None)
        except Exception:
            return s
    ts = pd.to_datetime(series_or_ts, errors="coerce")
    if ts is pd.NaT or pd.isna(ts):
        return ts
    try:
        if ts.tzinfo is None:
            ts = ts.tz_localize("UTC")
        return ts.tz_convert(PARIS_TZ).tz_localize(None)
    except Exception:
        return ts


# ---------------------------------------------------------------------------
# Centralized mappings (used in data preparation and UI rendering)
# ---------------------------------------------------------------------------
SURFACE_MAP = {
    "Hard": "Dur",
    "Grass": "Gazon",
    "Clay": "Terre battue",
}

LEVEL_MAP = {
    "C": "Challenger",
    "A": "ATP 250/500",
    "G": "Grand Chelem",
    "M": "Masters 1000",
    "I": "WTA 250",
    "P": "WTA 500",
    "PM": "WTA 1000",
}

ROUND_MAP = {
    "F": "Finale",
    "SF": "Demi-finale",
    "QF": "Quart de finale",
    "R16": "8emes de finale",
    "R32": "16emes de finale",
    "R64": "32emes de finale",
    "R128": "64emes de finale",
    "RR": "Round Robin",
}


def to_csv_bytes(df) -> bytes:
    """Serialize a DataFrame to UTF-8 CSV bytes (BOM-prefixed for Excel compatibility)."""
    try:
        return ("\ufeff" + df.to_csv(index=False)).encode("utf-8")
    except Exception:
        return b""
