"""
TheSportsDB API client as alternative NBA data source.
TheSportsDB: https://www.thesportsdb.com/
Free tier: 30 requests per minute (much better than BallDontLie's 5 req/min)

Note: TheSportsDB may not have detailed game logs like nba_api.
This is a placeholder implementation - may need to verify available endpoints.
"""
from typing import Optional, Dict, List
import requests
import pandas as pd
import time
import threading
from datetime import datetime

# TheSportsDB rate limiting
# Free tier: 30 requests/minute = 2 seconds between requests minimum
_THESPORTSDB_SEMAPHORE = threading.Semaphore(1)  # Only 1 concurrent request
_THESPORTSDB_LAST_REQUEST_TIME = 0.0
_THESPORTSDB_MIN_DELAY = 2.0  # 2 seconds = 30 requests/minute

# TheSportsDB player ID mapping cache
_thesportsdb_player_cache: Dict[str, Optional[str]] = {}

def find_thesportsdb_player_id(player_name: str, nba_player_id: str) -> Optional[str]:
    """
    Find TheSportsDB player ID by searching for player name.
    TheSportsDB uses different player IDs than NBA API.
    """
    global _THESPORTSDB_LAST_REQUEST_TIME
    
    # Check cache first
    cache_key = f"{nba_player_id}_{player_name.lower()}"
    if cache_key in _thesportsdb_player_cache:
        return _thesportsdb_player_cache[cache_key]
    
    try:
        # Rate limiting: ensure minimum delay between requests
        with _THESPORTSDB_SEMAPHORE:
            time_since_last = time.time() - _THESPORTSDB_LAST_REQUEST_TIME
            if time_since_last < _THESPORTSDB_MIN_DELAY:
                sleep_time = _THESPORTSDB_MIN_DELAY - time_since_last
                time.sleep(sleep_time)
            
            # Search for player by name
            # Note: TheSportsDB API structure may vary - this is a placeholder
            url = "https://www.thesportsdb.com/api/v1/json/3/searchplayers.php"
            params = {
                "p": player_name,
                "s": "basketball_nba"  # NBA sport
            }
            
            max_retries = 3
            for retry in range(max_retries):
                try:
                    response = requests.get(url, params=params, timeout=10)
                    _THESPORTSDB_LAST_REQUEST_TIME = time.time()
                    
                    if response.status_code == 429:
                        wait_time = (2 ** retry) * 5
                        print(f"[THESPORTSDB] Rate limited (429), waiting {wait_time}s")
                        time.sleep(wait_time)
                        continue
                    
                    if response.status_code == 200:
                        data = response.json()
                        players = data.get("player", [])
                        
                        if players:
                            # Find best match
                            player_name_lower = player_name.lower()
                            for player in players:
                                full_name = player.get("strPlayer", "").lower()
                                if player_name_lower in full_name or full_name in player_name_lower:
                                    tsdb_id = player.get("idPlayer")
                                    _thesportsdb_player_cache[cache_key] = tsdb_id
                                    return tsdb_id
                    
                    _thesportsdb_player_cache[cache_key] = None
                    return None
                    
                except requests.exceptions.RequestException as e:
                    if retry < max_retries - 1:
                        wait_time = (2 ** retry) * 2
                        print(f"[THESPORTSDB] Request error finding player {player_name} (retry {retry + 1}/{max_retries}): {str(e)[:100]}")
                        time.sleep(wait_time)
                    else:
                        raise
        
        _thesportsdb_player_cache[cache_key] = None
        return None
    except Exception as e:
        print(f"[THESPORTSDB] Error finding player {player_name}: {str(e)[:100]}")
        _thesportsdb_player_cache[cache_key] = None
        return None

def fetch_player_games_thesportsdb(player_name: str, nba_player_id: str, last_n: int = 20) -> Optional[pd.DataFrame]:
    """
    Fetch player game logs from TheSportsDB API.
    Returns DataFrame in same format as nba_api, or None if fails.
    
    NOTE: TheSportsDB may not have detailed game-by-game statistics.
    This is a placeholder - actual implementation depends on available endpoints.
    """
    global _THESPORTSDB_LAST_REQUEST_TIME
    
    try:
        # Find TheSportsDB player ID
        tsdb_player_id = find_thesportsdb_player_id(player_name, nba_player_id)
        if not tsdb_player_id:
            return None
        
        # NOTE: TheSportsDB may not have game-by-game stats endpoint
        # This would need to be verified against their actual API documentation
        # For now, return None to indicate not available
        print(f"[THESPORTSDB] Game logs endpoint not yet implemented - TheSportsDB may not provide game-by-game stats")
        return None
        
    except Exception as e:
        print(f"[THESPORTSDB] Error fetching games for {player_name}: {str(e)[:100]}")
        return None

