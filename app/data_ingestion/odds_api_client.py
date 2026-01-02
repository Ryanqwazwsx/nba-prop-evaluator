"""
The Odds API Client
Replaces PrizePicks API for player props.
Uses The Odds API (the-odds-api.com) as backup to ODDSPAPI.
"""
from __future__ import annotations

import os
import time
from typing import Dict, List, Optional
from datetime import datetime
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from app.schemas import Prop

# The Odds API key - only for The Odds API (the-odds-api.com), not ODDSPAPI
# ODDSPAPI keys are UUIDs like: a494a6a3-c2d7-4152-8a5a-018267813da2
# The Odds API keys are typically shorter alphanumeric strings
ODDS_API_KEY = os.getenv("ODDS_API_KEY", "")
ODDS_API_BASE_URL = "https://api.the-odds-api.com/v4"  # The Odds API base URL

if not ODDS_API_KEY:
    print("[WARNING] ODDS_API_KEY not set. The Odds API features will not work.")
else:
    print(f"[ODDS-API] Using The Odds API (the-odds-api.com) - Key: {ODDS_API_KEY[:8]}...")


class OddsAPIClient:
    """Client for The Odds API (the-odds-api.com) player props."""
    
    def __init__(self):
        self.session = requests.Session()
        # The Odds API uses query params for API key, not headers
        self.session.headers.update({
            "Content-Type": "application/json"
        })
        self._rate_limit_delay = 0.5  # 500ms between requests to respect rate limits
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict:
        """Make API request with rate limiting."""
        time.sleep(self._rate_limit_delay)
        url = f"{ODDS_API_BASE_URL}/{endpoint}"
        
        if params is None:
            params = {}
        
        # The Odds API requires apiKey in query params
        params["apiKey"] = ODDS_API_KEY
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            error_body = ""
            try:
                error_body = response.text[:500]
            except:
                pass
            print(f"[ODDS-API] HTTP error for {endpoint}: Status {response.status_code}")
            print(f"[ODDS-API] URL was: {url}")
            # Don't print API key in params
            safe_params = {k: v for k, v in params.items() if k != "apiKey"}
            safe_params["apiKey"] = f"***{ODDS_API_KEY[-4:]}" if ODDS_API_KEY else "NOT_SET"
            print(f"[ODDS-API] Params were: {safe_params}")
            print(f"[ODDS-API] Response: {error_body}")
            if response.status_code == 401:
                print(f"[ODDS-API] Authentication failed - check API key (key length: {len(ODDS_API_KEY) if ODDS_API_KEY else 0})")
            raise
        except requests.exceptions.ConnectionError as e:
            print(f"[ODDS-API] Connection error for {endpoint}: {str(e)[:200]}")
            print(f"[ODDS-API] URL was: {url}")
            raise
        except Exception as e:
            print(f"[ODDS-API] Request error for {endpoint}: {str(e)[:200]}")
            print(f"[ODDS-API] URL was: {url}")
            raise
    
    def fetch_board(self, force_refresh: bool = True) -> List[Prop]:
        """
        Fetch all NBA player props from The Odds API.
        Returns list of Prop objects.
        """
        if not ODDS_API_KEY:
            print("[ODDS-API] API key not set, returning empty list")
            return []
        
        try:
            # The Odds API endpoint format
            games = self._make_request("sports/basketball_nba/events")
            
            # Check if games is a list or dict with games inside
            if isinstance(games, dict):
                games = games.get("data", games.get("events", games.get("results", [])))
            
            if not games or len(games) == 0:
                print("[ODDS-API] No games found")
                return []
            
            all_props: List[Prop] = []
            
            # For each game, get player props
            for game in games:
                game_id = game.get("id") or game.get("event_id")
                if not game_id:
                    continue
                
                # The Odds API endpoint
                props_data = self._make_request(
                    f"sports/basketball_nba/events/{game_id}/odds",
                    params={"markets": "player_points,player_rebounds,player_assists,player_turnovers", "regions": "us"}
                )
                
                # Check response structure
                if isinstance(props_data, dict):
                    if "data" in props_data:
                        props_data = props_data["data"]
                    elif "results" in props_data:
                        props_data = props_data["results"]
                
                if not props_data or "bookmakers" not in props_data:
                    continue
                
                # Extract props from bookmakers
                for bookmaker in props_data.get("bookmakers", []):
                    for market in bookmaker.get("markets", []):
                        for outcome in market.get("outcomes", []):
                            prop = self._parse_prop(outcome, market, game)
                            if prop:
                                all_props.append(prop)
            
            print(f"[ODDS-API] Fetched {len(all_props)} props")
            return all_props
            
        except Exception as e:
            print(f"[ODDS-API] Error fetching props: {str(e)[:100]}")
            return []
    
    def _parse_prop(
        self,
        outcome: Dict,
        market: Dict,
        game: Dict
    ) -> Optional[Prop]:
        """Parse a single prop from The Odds API response."""
        try:
            # Extract player name
            player_name = outcome.get("description", "").strip()
            if not player_name:
                return None
            
            # Map market type to stat type
            market_key = market.get("key", "")
            stat_type_map = {
                "player_points": "Points",
                "player_rebounds": "Rebounds",
                "player_assists": "Assists",
                "player_turnovers": "Turnovers"
            }
            
            stat_type = stat_type_map.get(market_key)
            if not stat_type:
                return None
            
            # Get line
            point = outcome.get("point", 0)
            if not point:
                return None
            
            # Extract team info
            home_team = game.get("home_team", "")
            away_team = game.get("away_team", "")
            
            # Determine which team the player is on (simplified - would need player lookup)
            player_team = home_team  # Default, would need to check
            opponent = away_team if player_team == home_team else home_team
            
            # Create Prop object
            prop = Prop(
                playerId=outcome.get("id", ""),
                playerName=player_name,
                team=player_team,
                opponent=opponent,
                statType=stat_type,
                line=float(point),
                directionOptions=["MORE", "LESS"],
                gameTime=datetime.fromisoformat(game.get("commence_time", "").replace("Z", "+00:00")) if game.get("commence_time") else None,
                payoutType="standard",
                rawBoardSource={"outcome": outcome, "market": market, "game": game}
            )
            
            return prop
            
        except Exception as e:
            print(f"[ODDS-API] Error parsing prop: {str(e)[:100]}")
            return None

