"""
Persistent disk caching for player game logs to reduce API calls.
Stores cached data to disk so it persists across server restarts.
"""
import os
import json
import pickle
import time
from typing import Optional, Dict, Tuple
import pandas as pd
from pathlib import Path

# Cache directory
CACHE_DIR = Path(__file__).parent.parent / ".cache"
CACHE_DIR.mkdir(exist_ok=True)

# Cache file paths
GAMELOG_CACHE_FILE = CACHE_DIR / "player_gamelogs.pkl"
CACHE_METADATA_FILE = CACHE_DIR / "cache_metadata.json"

def load_persistent_cache() -> Dict[str, Tuple[pd.DataFrame, Dict, float]]:
    """
    Load cached game logs from disk.
    Returns: {cache_key: (gamelog_df, stats_dict, timestamp)}
    """
    if not GAMELOG_CACHE_FILE.exists():
        return {}
    
    try:
        with open(GAMELOG_CACHE_FILE, 'rb') as f:
            cache_data = pickle.load(f)
        print(f"[CACHE] Loaded {len(cache_data)} cached game logs from disk")
        return cache_data
    except Exception as e:
        print(f"[CACHE] Error loading persistent cache: {str(e)[:100]}")
        return {}

def save_persistent_cache(cache_data: Dict[str, Tuple[pd.DataFrame, Dict, float]]):
    """
    Save cached game logs to disk.
    Only saves entries that are less than 7 days old to prevent cache bloat.
    """
    try:
        # Filter out old entries (older than 7 days)
        current_time = time.time()
        filtered_cache = {
            key: value for key, value in cache_data.items()
            if current_time - value[2] < (7 * 24 * 3600)  # 7 days
        }
        
        with open(GAMELOG_CACHE_FILE, 'wb') as f:
            pickle.dump(filtered_cache, f)
        
        # Save metadata
        metadata = {
            "last_updated": current_time,
            "entry_count": len(filtered_cache),
            "cache_size_mb": os.path.getsize(GAMELOG_CACHE_FILE) / (1024 * 1024)
        }
        with open(CACHE_METADATA_FILE, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"[CACHE] Saved {len(filtered_cache)} game logs to disk ({metadata['cache_size_mb']:.2f} MB)")
    except Exception as e:
        print(f"[CACHE] Error saving persistent cache: {str(e)[:100]}")

def get_cache_key(player_id: str, season: str) -> str:
    """Generate cache key for player and season."""
    return f"{player_id}_{season}"

def should_invalidate_cache(cached_df: pd.DataFrame, cache_timestamp: float, cache_ttl: int) -> bool:
    """
    Smart cache invalidation: only invalidate if:
    1. Cache is older than TTL, OR
    2. New games have been played since cache was created
    
    Returns True if cache should be invalidated.
    """
    # Check TTL
    if time.time() - cache_timestamp > cache_ttl:
        return True
    
    # Check if new games might have been played
    # If the most recent game in cache is older than 2 days, likely no new games
    if cached_df is not None and len(cached_df) > 0:
        try:
            cached_df["GAME_DATE"] = pd.to_datetime(cached_df["GAME_DATE"])
            most_recent_game = cached_df["GAME_DATE"].max()
            days_since_last_game = (pd.Timestamp.now() - most_recent_game).days
            
            # If last game was more than 2 days ago and cache is less than 24 hours old,
            # keep using cache (no new games likely)
            if days_since_last_game > 2 and (time.time() - cache_timestamp) < 86400:
                return False
        except Exception:
            pass
    
    return False

