"""
API-Sports Client
Replaces NBA API for player stats, team stats, and player lookup.
API Documentation: https://api-sports.io/documentation/nba/v2
"""
from __future__ import annotations

import os
import time
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import requests
from tenacity import retry, stop_after_attempt, wait_exponential
import pandas as pd

# API-Sports uses v3.api-sports.io endpoint
API_SPORTS_BASE_URL = "https://v3.api-sports.io"
API_SPORTS_KEY = os.getenv("API_SPORTS_KEY", "")

if not API_SPORTS_KEY:
    print("[WARNING] API_SPORTS_KEY not set. API-Sports features will not work.")


class APISportsClient:
    """Client for API-Sports NBA API."""
    
    def __init__(self):
        self.session = requests.Session()
        # API-Sports uses x-apisports-key header (not x-rapidapi-key)
        self.session.headers.update({
            "x-apisports-key": API_SPORTS_KEY
        })
        self._player_cache: Dict[str, Dict] = {}  # name -> player data
        self._team_cache: Dict[str, Dict] = {}  # abbrev -> team data
        self._rate_limit_delay = 0.1  # 100ms between requests (300 req/day = ~1 req/5 min)
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make API request with rate limiting."""
        time.sleep(self._rate_limit_delay)
        url = f"{API_SPORTS_BASE_URL}/{endpoint}"
        try:
            response = self.session.get(url, params=params or {}, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError as e:
            print(f"[API-SPORTS] Connection error for {endpoint}: {str(e)[:200]}")
            print(f"[API-SPORTS] URL was: {url}")
            print(f"[API-SPORTS] Params were: {params}")
            raise
        except requests.exceptions.HTTPError as e:
            error_body = ""
            try:
                error_body = response.text[:500]
            except:
                pass
            print(f"[API-SPORTS] HTTP error for {endpoint}: Status {response.status_code}")
            print(f"[API-SPORTS] URL was: {url}")
            print(f"[API-SPORTS] Params were: {params}")
            print(f"[API-SPORTS] Response: {error_body}")
            if response.status_code == 401:
                print(f"[API-SPORTS] Authentication failed - check API key (key length: {len(API_SPORTS_KEY) if API_SPORTS_KEY else 0})")
            raise
        except Exception as e:
            print(f"[API-SPORTS] Request error for {endpoint}: {str(e)[:200]}")
            print(f"[API-SPORTS] URL was: {url}")
            raise
    
    def find_player_id(self, player_name: str) -> Optional[str]:
        """
        Find player ID by name.
        Returns player ID as string, or None if not found.
        """
        # Check cache first
        if player_name.lower() in self._player_cache:
            return str(self._player_cache[player_name.lower()]["id"])
        
        try:
            # Search for players - API-Sports uses /basketball/nba/players endpoint
            # Try both "search" and "name" parameters
            data = self._make_request("basketball/nba/players", params={"search": player_name})
            
            # Check response structure - API-Sports returns {"response": [...], "errors": [...]}
            if not isinstance(data, dict):
                print(f"[API-SPORTS] Unexpected response type for player search: {type(data)}")
                return None
            
            # Log response structure for debugging
            if "errors" in data and data["errors"]:
                print(f"[API-SPORTS] API errors: {data['errors']}")
            
            response_data = data.get("response", [])
            if not isinstance(response_data, list):
                print(f"[API-SPORTS] Response is not a list: {type(response_data)}, keys: {list(data.keys()) if isinstance(data, dict) else 'N/A'}")
                return None
            
            if len(response_data) > 0:
                # Find best match
                for player in data["response"]:
                    if player_name.lower() in player.get("firstname", "").lower() + " " + player.get("lastname", "").lower():
                        player_id = str(player["id"])
                        # Cache it
                        self._player_cache[player_name.lower()] = {
                            "id": player_id,
                            "name": f"{player.get('firstname', '')} {player.get('lastname', '')}",
                            "team": player.get("team", {}).get("id")
                        }
                        return player_id
            
            return None
        except (requests.exceptions.ConnectionError, requests.exceptions.HTTPError, Exception) as e:
            # All errors are non-fatal - will fallback to NBA API
            error_type = type(e).__name__
            print(f"[API-SPORTS] Error finding player '{player_name}' ({error_type}): {str(e)[:100]}")
            return None
    
    def get_player_games(
        self,
        player_id: str,
        season: Optional[str] = None,
        last_n: int = 20
    ) -> Optional[pd.DataFrame]:
        """
        Get player game logs.
        Returns DataFrame with columns: GAME_DATE, PTS, REB, AST, TOV, MIN, MATCHUP, etc.
        """
        try:
            # Get current season if not provided
            if not season:
                now = datetime.now()
                if now.month >= 10:
                    season = f"{now.year}-{str(now.year + 1)[2:]}"
                else:
                    season = f"{now.year - 1}-{str(now.year)[2:]}"
            
            # API-Sports uses season format: "2024" for 2024-25 season
            season_year = season.split("-")[0]
            
            # API-Sports uses /basketball/nba/players/statistics endpoint
            # Try with player ID and season
            params = {
                "id": player_id,
                "season": season_year
            }
            data = self._make_request("basketball/nba/players/statistics", params=params)
            
            # Check response structure
            if not isinstance(data, dict):
                print(f"[API-SPORTS] Unexpected response type for player stats: {type(data)}")
                return None
            
            if "errors" in data and data["errors"]:
                print(f"[API-SPORTS] API errors: {data['errors']}")
            
            response_data = data.get("response", [])
            if not isinstance(response_data, list):
                print(f"[API-SPORTS] Response is not a list: {type(response_data)}, keys: {list(data.keys()) if isinstance(data, dict) else 'N/A'}")
                return None
            
            if len(response_data) == 0:
                return None
            
            # Convert to DataFrame
            games = []
            for game in response_data:
                games.append({
                    "GAME_DATE": game.get("game", {}).get("date", {}).get("start", ""),
                    "PTS": float(game.get("points", 0) or 0),
                    "REB": float(game.get("totReb", 0) or 0),
                    "AST": float(game.get("assists", 0) or 0),
                    "TOV": float(game.get("turnovers", 0) or 0),
                    "STL": float(game.get("steals", 0) or 0),
                    "BLK": float(game.get("blocks", 0) or 0),
                    "MIN": float(game.get("min", "0:00").split(":")[0]) if game.get("min") else 0.0,
                    "MATCHUP": f"{game.get('team', {}).get('name', '')} vs {game.get('opponents', [{}])[0].get('name', '')}" if game.get('opponents') else "",
                    "WL": "W" if game.get("game", {}).get("status", {}).get("long") == "Finished" else "L"
                })
            
            if not games:
                return None
            
            df = pd.DataFrame(games)
            df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"], errors='coerce')
            df = df.sort_values("GAME_DATE", ascending=False).head(last_n)
            
            return df
            
        except (requests.exceptions.ConnectionError, requests.exceptions.HTTPError, Exception) as e:
            # All errors are non-fatal - will fallback to NBA API
            error_type = type(e).__name__
            print(f"[API-SPORTS] Error getting games for player {player_id} ({error_type}): {str(e)[:100]}")
            return None
    
    def get_team_defensive_stats(self, team_abbrev: str, season: Optional[str] = None) -> Dict:
        """
        Get team defensive statistics.
        Returns dict with: defensive_rating, pace, points_allowed, etc.
        """
        try:
            # Get team ID first
            team_id = self._get_team_id(team_abbrev)
            if not team_id:
                return {"defensive_rating": 115.0, "pace": 100.0}  # League averages
            
            # Get current season if not provided
            if not season:
                now = datetime.now()
                if now.month >= 10:
                    season = f"{now.year}-{str(now.year + 1)[2:]}"
                else:
                    season = f"{now.year - 1}-{str(now.year)[2:]}"
            
            season_year = season.split("-")[0]
            
            params = {
                "id": team_id,
                "season": season_year
            }
            
            # API-Sports uses /basketball/nba/teams/statistics endpoint
            data = self._make_request("basketball/nba/teams/statistics", params=params)
            
            if not data.get("response") or len(data["response"]) == 0:
                return {"defensive_rating": 115.0, "pace": 100.0}
            
            stats = data["response"][0]
            
            # Calculate defensive rating (points allowed per 100 possessions)
            points_allowed = float(stats.get("points", {}).get("against", {}).get("average", 115.0))
            # Estimate pace (API-Sports may not have pace directly)
            pace = float(stats.get("games", {}).get("played", 1))
            
            return {
                "defensive_rating": points_allowed,
                "pace": 100.0,  # Default, would need to calculate from possessions
                "points_allowed": points_allowed
            }
            
        except (requests.exceptions.ConnectionError, requests.exceptions.HTTPError, Exception) as e:
            # All errors are non-fatal - will use league averages
            error_type = type(e).__name__
            print(f"[API-SPORTS] Error getting team stats for {team_abbrev} ({error_type}): {str(e)[:100]}")
            return {"defensive_rating": 115.0, "pace": 100.0}
    
    def _get_team_id(self, abbrev: str) -> Optional[str]:
        """Get team ID from abbreviation."""
        if abbrev.upper() in self._team_cache:
            return str(self._team_cache[abbrev.upper()]["id"])
        
        try:
            # Map abbreviations to team names
            team_map = {
                "ATL": "Atlanta Hawks", "BOS": "Boston Celtics", "BKN": "Brooklyn Nets",
                "CHA": "Charlotte Hornets", "CHI": "Chicago Bulls", "CLE": "Cleveland Cavaliers",
                "DAL": "Dallas Mavericks", "DEN": "Denver Nuggets", "DET": "Detroit Pistons",
                "GSW": "Golden State Warriors", "HOU": "Houston Rockets", "IND": "Indiana Pacers",
                "LAC": "LA Clippers", "LAL": "Los Angeles Lakers", "MEM": "Memphis Grizzlies",
                "MIA": "Miami Heat", "MIL": "Milwaukee Bucks", "MIN": "Minnesota Timberwolves",
                "NOP": "New Orleans Pelicans", "NYK": "New York Knicks", "OKC": "Oklahoma City Thunder",
                "ORL": "Orlando Magic", "PHI": "Philadelphia 76ers", "PHX": "Phoenix Suns",
                "POR": "Portland Trail Blazers", "SAC": "Sacramento Kings", "SAS": "San Antonio Spurs",
                "TOR": "Toronto Raptors", "UTA": "Utah Jazz", "WAS": "Washington Wizards"
            }
            
            team_name = team_map.get(abbrev.upper())
            if not team_name:
                return None
            
            # API-Sports uses /basketball/nba/teams endpoint
            data = self._make_request("basketball/nba/teams", params={"search": team_name})
            
            if data.get("response") and len(data["response"]) > 0:
                team = data["response"][0]
                team_id = str(team["id"])
                self._team_cache[abbrev.upper()] = {"id": team_id, "name": team_name}
                return team_id
            
            return None
        except (requests.exceptions.ConnectionError, requests.exceptions.HTTPError, Exception) as e:
            # All errors are non-fatal
            error_type = type(e).__name__
            print(f"[API-SPORTS] Error getting team ID for {abbrev} ({error_type}): {str(e)[:100]}")
            return None

