from __future__ import annotations

import os
from datetime import datetime
from typing import Dict, List, Optional
from functools import lru_cache

# Lazy import to avoid segfaults if Java/nbainjuries has issues
_nbainjuries_client = None
NBAINJURIES_AVAILABLE = False

def _try_import_nbainjuries():
    """Lazy import of nbainjuries to avoid segfaults at module load time."""
    global _nbainjuries_client, NBAINJURIES_AVAILABLE
    if _nbainjuries_client is not None:
        return NBAINJURIES_AVAILABLE
    try:
        from nbainjuries import injury as nbainjuries_client
        _nbainjuries_client = nbainjuries_client
        NBAINJURIES_AVAILABLE = True
        return True
    except (ImportError, Exception) as e:
        print(f"Warning: nbainjuries not available: {e}")
        NBAINJURIES_AVAILABLE = False
        return False


class InjuryClient:
    """
    Fetches injury info using nbainjuries package.
    Returns list of injury dicts with player, status, reason fields.
    """

    def __init__(self, refresh_seconds: int = 3600):
        self.refresh_seconds = refresh_seconds
        self._last_fetch_time = 0.0
        self._cached_data: List[Dict] = []

    def fetch_injuries(self) -> List[Dict]:
        """
        Fetch injury reports from nbainjuries.
        Returns list of dicts with keys: player, status, reason, Player Name, Current Status, Reason
        """
        # Try lazy import
        if not _try_import_nbainjuries():
            return []
        
        # Simple TTL cache
        now = datetime.now().timestamp()
        if (now - self._last_fetch_time) < self.refresh_seconds and self._cached_data:
            return self._cached_data

        try:
            # Try to fetch the latest report (5 PM ET, then 3 PM, then 11 AM, then yesterday)
            today = datetime.now()
            from datetime import timedelta
            yesterday = today - timedelta(days=1)
            
            report_times = [
                today.replace(hour=17, minute=0, second=0, microsecond=0),
                today.replace(hour=15, minute=0, second=0, microsecond=0),
                today.replace(hour=11, minute=0, second=0, microsecond=0),
                yesterday.replace(hour=17, minute=0, second=0, microsecond=0),
                yesterday.replace(hour=15, minute=0, second=0, microsecond=0),
            ]
            
            injuries_data = []
            for rt in report_times:
                if datetime.now() > rt:  # Only try reports that should have been published
                    try:
                        # Suppress stdout to hide validation error messages from nbainjuries
                        import sys
                        from io import StringIO
                        old_stdout = sys.stdout
                        sys.stdout = StringIO()
                        try:
                            data = _nbainjuries_client.get_reportdata(rt, return_df=False)
                        finally:
                            sys.stdout = old_stdout
                        
                        if data and len(data) > 0:
                            injuries_data = data
                            break
                    except (Exception, ValueError, AttributeError) as e:
                        # Validation errors and other exceptions are expected
                        # Continue trying other report times
                        continue
            
            # Convert to list format expected by main.py
            result = []
            for item in injuries_data:
                player_name = item.get("Player Name") or item.get("player") or ""
                status = item.get("Current Status") or item.get("status") or ""
                reason = item.get("Reason") or item.get("reason") or ""
                if player_name:
                    result.append({
                        "player": player_name,
                        "Player Name": player_name,
                        "status": status,
                        "Current Status": status,
                        "reason": reason,
                        "Reason": reason,
                    })
            
            self._cached_data = result
            self._last_fetch_time = now
            return result
            
        except Exception as e:
            # Return cached data if available, otherwise empty list
            print(f"Error fetching injuries: {e}")
            return self._cached_data if self._cached_data else []

