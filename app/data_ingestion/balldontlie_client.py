"""
BallDontLie API client as fallback for NBA player game logs.
BallDontLie is a free NBA API: https://www.balldontlie.io/

Rate Limits (Free Tier):
- 5 requests per minute
- Returns 429 Too Many Requests if exceeded

We implement rate limiting with:
- Semaphore to limit concurrent requests
- Minimum 12 second delay between requests (5 req/min = 12s/req)
- Exponential backoff on 429 errors
"""
from typing import Optional, Dict, List
import requests
import pandas as pd
import time
import threading
from datetime import datetime

# BallDontLie rate limiting
# Free tier: 5 requests/minute = 12 seconds between requests minimum
_BALLDONTLIE_SEMAPHORE = threading.Semaphore(1)  # Only 1 concurrent request
_BALLDONTLIE_LAST_REQUEST_TIME = 0.0
_BALLDONTLIE_MIN_DELAY = 12.0  # 12 seconds = 5 requests/minute

# BallDontLie player ID mapping cache (maps NBA player IDs to BallDontLie IDs)
_ball_dont_lie_player_cache: Dict[str, Optional[int]] = {}

def find_balldontlie_player_id(player_name: str, nba_player_id: str) -> Optional[int]:
    """
    Find BallDontLie player ID by searching for player name.
    BallDontLie uses different player IDs than NBA API.
    Respects rate limits: 5 requests/minute (12s delay between requests).
    """
    global _BALLDONTLIE_LAST_REQUEST_TIME
    
    # Check cache first
    cache_key = f"{nba_player_id}_{player_name.lower()}"
    if cache_key in _ball_dont_lie_player_cache:
        return _ball_dont_lie_player_cache[cache_key]
    
    try:
        # Rate limiting: ensure minimum delay between requests
        with _BALLDONTLIE_SEMAPHORE:
            time_since_last = time.time() - _BALLDONTLIE_LAST_REQUEST_TIME
            if time_since_last < _BALLDONTLIE_MIN_DELAY:
                sleep_time = _BALLDONTLIE_MIN_DELAY - time_since_last
                time.sleep(sleep_time)
            
            # Search for player by name
            url = "https://www.balldontlie.io/api/v1/players"
            params = {"search": player_name}
            
            max_retries = 3
            for retry in range(max_retries):
                try:
                    response = requests.get(url, params=params, timeout=10)
                    _BALLDONTLIE_LAST_REQUEST_TIME = time.time()
                    
                    if response.status_code == 429:
                        # Rate limited - wait longer and retry
                        wait_time = (2 ** retry) * 10  # 10s, 20s, 40s
                        print(f"[BALLDONTLIE] Rate limited (429), waiting {wait_time}s before retry {retry + 1}/{max_retries}")
                        time.sleep(wait_time)
                        continue
                    
                    if response.status_code == 200:
                        data = response.json()
                        players = data.get("data", [])
                        
                        # Find best match
                        player_name_lower = player_name.lower()
                        for player in players:
                            full_name = f"{player.get('first_name', '')} {player.get('last_name', '')}".lower()
                            if player_name_lower in full_name or full_name in player_name_lower:
                                bdl_id = player.get("id")
                                _ball_dont_lie_player_cache[cache_key] = bdl_id
                                return bdl_id
                        
                        _ball_dont_lie_player_cache[cache_key] = None
                        return None
                    else:
                        print(f"[BALLDONTLIE] HTTP {response.status_code} finding player {player_name}")
                        _ball_dont_lie_player_cache[cache_key] = None
                        return None
                        
                except requests.exceptions.RequestException as e:
                    if retry < max_retries - 1:
                        wait_time = (2 ** retry) * 5
                        print(f"[BALLDONTLIE] Request error finding player {player_name} (retry {retry + 1}/{max_retries}): {str(e)[:100]}")
                        time.sleep(wait_time)
                    else:
                        raise
        
        _ball_dont_lie_player_cache[cache_key] = None
        return None
    except Exception as e:
        print(f"[BALLDONTLIE] Error finding player {player_name}: {str(e)[:100]}")
        _ball_dont_lie_player_cache[cache_key] = None
        return None

def fetch_player_games_balldontlie(player_name: str, nba_player_id: str, last_n: int = 20) -> Optional[pd.DataFrame]:
    """
    Fetch player game logs from BallDontLie API.
    Returns DataFrame in same format as nba_api, or None if fails.
    Respects rate limits: 5 requests/minute (12s delay between requests).
    """
    global _BALLDONTLIE_LAST_REQUEST_TIME
    
    try:
        # Find BallDontLie player ID (this already handles rate limiting)
        bdl_player_id = find_balldontlie_player_id(player_name, nba_player_id)
        if not bdl_player_id:
            return None
        
        # Fetch stats with rate limiting
        url = f"https://www.balldontlie.io/api/v1/stats"
        params = {
            "player_ids[]": bdl_player_id,
            "per_page": last_n
        }
        
        max_retries = 3
        for retry in range(max_retries):
            try:
                # Rate limiting: ensure minimum delay between requests
                with _BALLDONTLIE_SEMAPHORE:
                    time_since_last = time.time() - _BALLDONTLIE_LAST_REQUEST_TIME
                    if time_since_last < _BALLDONTLIE_MIN_DELAY:
                        sleep_time = _BALLDONTLIE_MIN_DELAY - time_since_last
                        time.sleep(sleep_time)
                    
                    response = requests.get(url, params=params, timeout=10)
                    _BALLDONTLIE_LAST_REQUEST_TIME = time.time()
                    
                    if response.status_code == 429:
                        # Rate limited - wait longer and retry
                        wait_time = (2 ** retry) * 10  # 10s, 20s, 40s
                        print(f"[BALLDONTLIE] Rate limited (429) fetching games for {player_name}, waiting {wait_time}s")
                        time.sleep(wait_time)
                        continue
                    
                    if response.status_code != 200:
                        print(f"[BALLDONTLIE] HTTP {response.status_code} fetching games for {player_name}")
                        return None
                    
                    data = response.json()
                    games = data.get("data", [])
                    
                    if not games:
                        return None
                    
                    break  # Success, exit retry loop
                    
            except requests.exceptions.RequestException as e:
                if retry < max_retries - 1:
                    wait_time = (2 ** retry) * 5
                    print(f"[BALLDONTLIE] Request error fetching games for {player_name} (retry {retry + 1}/{max_retries}): {str(e)[:100]}")
                    time.sleep(wait_time)
                else:
                    raise
        
        # Convert to DataFrame matching nba_api format
        games_data = []
        for game in games:
            game_info = game.get("game", {})
            games_data.append({
                "GAME_DATE": game_info.get("date", ""),
                "PTS": game.get("pts", 0),
                "REB": game.get("reb", 0),
                "AST": game.get("ast", 0),
                "FG3M": game.get("fg3m", 0),
                "STL": game.get("stl", 0),
                "BLK": game.get("blk", 0),
                "TOV": game.get("turnover", 0),
                "FGA": game.get("fga", 0),
                "FTA": game.get("fta", 0),
                "MIN": game.get("min", "0:00"),
                "MATCHUP": f"{game_info.get('home_team', {}).get('abbreviation', '')} vs {game_info.get('visitor_team', {}).get('abbreviation', '')}",
                "WL": "W" if game.get("game", {}).get("home_team_score", 0) > game.get("game", {}).get("visitor_team_score", 0) else "L"
            })
        
        df = pd.DataFrame(games_data)
        if len(df) > 0:
            df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
            df = df.sort_values("GAME_DATE")
            return df.tail(last_n)
        
        return None
    except Exception as e:
        print(f"[BALLDONTLIE] Error fetching games for {player_name}: {str(e)[:100]}")
        return None

