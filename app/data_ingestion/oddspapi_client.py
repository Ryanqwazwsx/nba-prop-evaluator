"""
ODDSPAPI Client
Alternative to The Odds API for player props.
API Documentation: https://oddspapi.io/
"""
from __future__ import annotations

import os
import time
from typing import Dict, List, Optional
from datetime import datetime
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from app.schemas import Prop

# ODDSPAPI API key - use provided key or environment variable
ODDSPAPI_KEY = os.getenv("ODDSPAPI_KEY", "a494a6a3-c2d7-4152-8a5a-018267813da2")
ODDSPAPI_BASE_URL = "https://api.oddspapi.com/v1"

if not ODDSPAPI_KEY:
    print("[WARNING] ODDSPAPI_KEY not set. ODDSPAPI features will not work.")
else:
    print(f"[ODDSPAPI] API key configured (key: {ODDSPAPI_KEY[:8]}...)")


class OddspapiClient:
    """Client for ODDSPAPI player props."""
    
    def __init__(self):
        self.session = requests.Session()
        # ODDSPAPI uses API key in header
        self.session.headers.update({
            "X-API-Key": ODDSPAPI_KEY,
            "Content-Type": "application/json"
        })
        self._rate_limit_delay = 0.5  # 500ms between requests
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make API request with rate limiting."""
        time.sleep(self._rate_limit_delay)
        url = f"{ODDSPAPI_BASE_URL}/{endpoint}"
        
        try:
            response = self.session.get(url, params=params or {}, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            error_body = ""
            try:
                error_body = response.text[:500]
            except:
                pass
            print(f"[ODDSPAPI] HTTP error for {endpoint}: Status {response.status_code}")
            print(f"[ODDSPAPI] URL was: {url}")
            print(f"[ODDSPAPI] Params were: {params}")
            print(f"[ODDSPAPI] Response: {error_body}")
            if response.status_code == 401:
                print(f"[ODDSPAPI] Authentication failed - check API key (key length: {len(ODDSPAPI_KEY) if ODDSPAPI_KEY else 0})")
            raise
        except requests.exceptions.ConnectionError as e:
            print(f"[ODDSPAPI] Connection error for {endpoint}: {str(e)[:200]}")
            print(f"[ODDSPAPI] URL was: {url}")
            raise
        except Exception as e:
            print(f"[ODDSPAPI] Request error for {endpoint}: {str(e)[:200]}")
            print(f"[ODDSPAPI] URL was: {url}")
            raise
    
    def fetch_board(self, force_refresh: bool = True) -> List[Prop]:
        """
        Fetch all NBA player props from ODDSPAPI.
        Returns list of Prop objects.
        """
        if not ODDSPAPI_KEY:
            print("[ODDSPAPI] API key not set, returning empty list")
            return []
        
        try:
            # Try different endpoint formats
            # Format 1: /sports/basketball/nba/odds
            # Format 2: /odds/basketball/nba
            # Format 3: /basketball/nba/props
            
            all_props: List[Prop] = []
            
            # Try common endpoint patterns
            endpoints_to_try = [
                "sports/basketball/nba/odds",
                "odds/basketball/nba",
                "basketball/nba/props",
                "sports/nba/player-props",
                "nba/player-props"
            ]
            
            for endpoint in endpoints_to_try:
                try:
                    data = self._make_request(endpoint, params={"sport": "basketball", "league": "nba"})
                    
                    # Check response structure
                    if isinstance(data, dict):
                        # Try different response keys
                        props_list = data.get("data", data.get("props", data.get("odds", data.get("results", []))))
                        if isinstance(props_list, list) and len(props_list) > 0:
                            for prop_data in props_list:
                                prop = self._parse_prop(prop_data)
                                if prop:
                                    all_props.append(prop)
                            if len(all_props) > 0:
                                break
                    elif isinstance(data, list):
                        for prop_data in data:
                            prop = self._parse_prop(prop_data)
                            if prop:
                                all_props.append(prop)
                        if len(all_props) > 0:
                            break
                except Exception as e:
                    print(f"[ODDSPAPI] Failed endpoint {endpoint}: {str(e)[:100]}")
                    continue
            
            if len(all_props) == 0:
                print("[ODDSPAPI] No props found from any endpoint")
                return []
            
            print(f"[ODDSPAPI] Fetched {len(all_props)} props")
            return all_props
            
        except Exception as e:
            print(f"[ODDSPAPI] Error fetching props: {str(e)[:200]}")
            return []
    
    def _parse_prop(self, prop_data: Dict) -> Optional[Prop]:
        """Parse a single prop from ODDSPAPI response."""
        try:
            # Extract player name - try different field names
            player_name = (
                prop_data.get("player_name") or 
                prop_data.get("player") or 
                prop_data.get("name") or
                prop_data.get("description", "")
            ).strip()
            
            if not player_name:
                return None
            
            # Extract stat type - try different field names
            stat_type_raw = (
                prop_data.get("stat_type") or
                prop_data.get("market") or
                prop_data.get("type") or
                prop_data.get("prop_type", "")
            )
            
            # Map to our stat types
            stat_type_map = {
                "points": "Points",
                "player_points": "Points",
                "rebounds": "Rebounds",
                "player_rebounds": "Rebounds",
                "assists": "Assists",
                "player_assists": "Assists",
                "turnovers": "Turnovers",
                "player_turnovers": "Turnovers",
                "fantasy_score": "Fantasy Score",
                "pra": "Pts+Rebs+Asts",
                "pts_rebs": "Pts+Rebs"
            }
            
            stat_type = stat_type_map.get(stat_type_raw.lower(), stat_type_raw)
            
            # Only include allowed categories
            allowed_categories = ["Rebounds", "Assists", "Fantasy Score", "Pts+Rebs+Asts", "Pts+Rebs", "Turnovers", "Points"]
            if stat_type not in allowed_categories:
                return None
            
            # Get line - try different field names
            line = (
                prop_data.get("line") or
                prop_data.get("total") or
                prop_data.get("over_under") or
                prop_data.get("value") or
                0
            )
            
            if not line or line == 0:
                return None
            
            # Extract team info
            home_team = prop_data.get("home_team", prop_data.get("home", ""))
            away_team = prop_data.get("away_team", prop_data.get("away", ""))
            player_team = prop_data.get("team", home_team)
            opponent = away_team if player_team == home_team else home_team
            
            # Extract game time
            game_time = None
            game_time_str = prop_data.get("game_time") or prop_data.get("start_time") or prop_data.get("commence_time")
            if game_time_str:
                try:
                    game_time = datetime.fromisoformat(str(game_time_str).replace("Z", "+00:00"))
                except:
                    pass
            
            # Create Prop object
            prop = Prop(
                playerId=prop_data.get("player_id", prop_data.get("id", "")),
                playerName=player_name,
                team=player_team,
                opponent=opponent,
                statType=stat_type,
                line=float(line),
                directionOptions=["MORE", "LESS"],
                gameTime=game_time,
                payoutType="standard",
                rawBoardSource=prop_data
            )
            
            return prop
            
        except Exception as e:
            print(f"[ODDSPAPI] Error parsing prop: {str(e)[:100]}")
            return None

