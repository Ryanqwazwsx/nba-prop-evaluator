from __future__ import annotations

from datetime import datetime, timedelta
from functools import lru_cache
from typing import Dict, Optional

# Optional import - has fallback if not available
try:
    from nbainjuries import injury
    NBAINJURIES_AVAILABLE = True
except ImportError:
    NBAINJURIES_AVAILABLE = False
    injury = None


@lru_cache(maxsize=8)
def fetch_injuries(date: Optional[str] = None) -> Dict[str, Dict]:
    """
    Fetch injury reports; returns map of player name lower -> status and reason.
    Falls back to empty dict if nbainjuries is not available.
    """
    if not NBAINJURIES_AVAILABLE or injury is None:
        return {}
    
    if date is None:
        date = datetime.utcnow().strftime("%Y-%m-%d")
    try:
        data = injury.get_reportdata(datetime.fromisoformat(date), return_df=False)
    except Exception:
        return {}
    out = {}
    for item in data:
        name = item.get("Player Name") or item.get("player") or ""
        status = item.get("Current Status") or item.get("status") or ""
        reason = item.get("Reason") or item.get("reason") or ""
        out[name.lower()] = {"status": status, "reason": reason}
    return out

