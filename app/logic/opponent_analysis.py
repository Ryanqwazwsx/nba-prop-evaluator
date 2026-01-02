"""
Opponent Analysis Module
Fetches and analyzes opponent defensive metrics, pace, and scheme information.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional
from datetime import datetime
import time
import pandas as pd
from nba_api.stats.endpoints import teamgamelog, teamdashboardbygeneralsplits, leaguedashteamstats


@dataclass
class OpponentMetrics:
    """Comprehensive opponent defensive and pace metrics."""
    defensive_rating: float  # Points allowed per 100 possessions
    pace: float  # Possessions per game
    vs_position_rank: float  # 0-100, defensive rank vs position
    scheme_type: str  # "zone", "man", "switch", "mixed"
    home_court: bool
    blowout_risk: float  # 0-1
    minutes_expectation: float
    usage_expectation: float


class OpponentAnalyzer:
    """Analyzes opponent defensive metrics and context."""
    
    def __init__(self):
        self._team_stats_cache: Dict[str, Dict] = {}
        self._defensive_ratings_cache: Dict[str, float] = {}
        self._pace_cache: Dict[str, float] = {}
        self._logged_errors: set = set()  # Track logged errors to reduce noise
    
    def _get_current_season(self) -> str:
        """Get current NBA season dynamically based on date."""
        now = datetime.now()
        # NBA season runs from October to June
        if now.month >= 10:
            # October-December: new season started
            return f"{now.year}-{str(now.year + 1)[2:]}"
        elif now.month >= 7:
            # July-September: off-season, use previous season
            return f"{now.year - 1}-{str(now.year)[2:]}"
        else:
            # January-June: still in current season
            return f"{now.year - 1}-{str(now.year)[2:]}"
    
    def _get_previous_season(self) -> str:
        """Get previous NBA season for fallback."""
        now = datetime.now()
        if now.month >= 10:
            return f"{now.year - 1}-{str(now.year)[2:]}"
        else:
            return f"{now.year - 2}-{str(now.year - 1)[2:]}"
    
    def get_opponent_metrics(
        self,
        opponent_abbrev: str,
        player_position: Optional[str] = None,
        is_home: bool = True
    ) -> OpponentMetrics:
        """
        Get comprehensive opponent metrics.
        
        Args:
            opponent_abbrev: Team abbreviation (e.g., "PHI", "LAL")
            player_position: Player position (e.g., "PG", "SG", "SF", "PF", "C")
            is_home: Whether player's team is home
        
        Returns:
            OpponentMetrics with all required data
        """
        # Get team ID from abbreviation
        team_id = self._get_team_id(opponent_abbrev)
        if not team_id:
            # Fallback to league averages
            return OpponentMetrics(
                defensive_rating=115.0,  # League average
                pace=100.0,  # League average
                vs_position_rank=50.0,  # Average
                scheme_type="mixed",
                home_court=not is_home,  # Opponent is home if player is away
                blowout_risk=0.2,
                minutes_expectation=32.0,
                usage_expectation=0.20
            )
        
        # Get defensive rating
        def_rating = self._get_defensive_rating(team_id)
        
        # Get pace
        pace = self._get_pace(team_id)
        
        # Get position-specific defense (simplified for now)
        vs_position_rank = self._get_position_defense_rank(team_id, player_position)
        
        # Scheme type (simplified - would need play-by-play data for accurate)
        scheme_type = "mixed"  # Default
        
        # Blowout risk (based on team strength differential)
        blowout_risk = self._estimate_blowout_risk(team_id)
        
        return OpponentMetrics(
            defensive_rating=def_rating,
            pace=pace,
            vs_position_rank=vs_position_rank,
            scheme_type=scheme_type,
            home_court=not is_home,
            blowout_risk=blowout_risk,
            minutes_expectation=32.0,  # Default, would be calculated from rotation
            usage_expectation=0.20  # Default, would be calculated from usage rates
        )
    
    def _get_team_id(self, abbrev: str) -> Optional[int]:
        """Get team ID from abbreviation."""
        # Team abbreviation to ID mapping
        team_map = {
            "ATL": 1610612737, "BOS": 1610612738, "BKN": 1610612751, "CHA": 1610612766,
            "CHI": 1610612741, "CLE": 1610612739, "DAL": 1610612742, "DEN": 1610612743,
            "DET": 1610612765, "GSW": 1610612744, "HOU": 1610612745, "IND": 1610612754,
            "LAC": 1610612746, "LAL": 1610612747, "MEM": 1610612763, "MIA": 1610612748,
            "MIL": 1610612749, "MIN": 1610612750, "NOP": 1610612740, "NYK": 1610612752,
            "OKC": 1610612760, "ORL": 1610612753, "PHI": 1610612755, "PHX": 1610612756,
            "POR": 1610612757, "SAC": 1610612758, "SAS": 1610612759, "TOR": 1610612761,
            "UTA": 1610612762, "WAS": 1610612764
        }
        return team_map.get(abbrev.upper())
    
    def _get_defensive_rating(self, team_id: int) -> float:
        """Get team defensive rating (points allowed per 100 possessions)."""
        if team_id in self._defensive_ratings_cache:
            return self._defensive_ratings_cache[team_id]
        
        current_season = self._get_current_season()
        previous_season = self._get_previous_season()
        seasons_to_try = [current_season]
        if previous_season != current_season:
            seasons_to_try.append(previous_season)
        
        for season in seasons_to_try:
        try:
                # Fetch team stats with retry logic
                max_retries = 2
                df = None
                for retry in range(max_retries):
                    try:
            stats = leaguedashteamstats.LeagueDashTeamStats(
                            season=season,
                measure_type_detailed_defense="Defense"
            )
            df = stats.get_data_frames()[0]
                        break  # Success
                    except Exception as api_error:
                        if retry < max_retries - 1:
                            time.sleep(0.3)  # Short wait before retry
                            continue
                        else:
                            raise  # Re-raise on final retry
                
                if df is None or df.empty:
                    continue  # Try next season
            
            # Find team and get defensive rating
            team_row = df[df["TEAM_ID"] == team_id]
            if not team_row.empty:
                def_rating = float(team_row["DEF_RATING"].iloc[0])
                self._defensive_ratings_cache[team_id] = def_rating
                    if season != current_season:
                        # Only log once per team to reduce noise
                        error_key = f"def_rating_{team_id}_fallback"
                        if error_key not in self._logged_errors:
                            print(f"[OPP] Using {season} defensive rating for team {team_id} (current season {current_season} unavailable)")
                            self._logged_errors.add(error_key)
                return def_rating
        except Exception as e:
                # Only log error once per team to reduce noise
                error_key = f"def_rating_{team_id}_{season}"
                if error_key not in self._logged_errors:
                    error_msg = str(e)[:100]
                    print(f"[OPP] Error fetching defensive rating for team {team_id} in {season}: {error_msg}")
                    self._logged_errors.add(error_key)
                continue  # Try next season
        
        # Fallback to league average if all seasons fail
        error_key = f"def_rating_{team_id}_final"
        if error_key not in self._logged_errors:
            print(f"[OPP] Using league average defensive rating (115.0) for team {team_id} - all seasons failed")
            self._logged_errors.add(error_key)
        return 115.0
    
    def _get_pace(self, team_id: int) -> float:
        """Get team pace (possessions per game)."""
        if team_id in self._pace_cache:
            return self._pace_cache[team_id]
        
        current_season = self._get_current_season()
        previous_season = self._get_previous_season()
        seasons_to_try = [current_season]
        if previous_season != current_season:
            seasons_to_try.append(previous_season)
        
        for season in seasons_to_try:
        try:
                # Fetch team stats with retry logic
                max_retries = 2
                df = None
                for retry in range(max_retries):
                    try:
            stats = leaguedashteamstats.LeagueDashTeamStats(
                            season=season,
                measure_type_detailed_defense="Base"
            )
            df = stats.get_data_frames()[0]
                        break  # Success
                    except Exception as api_error:
                        if retry < max_retries - 1:
                            time.sleep(0.3)  # Short wait before retry
                            continue
                        else:
                            raise  # Re-raise on final retry
                
                if df is None or df.empty:
                    continue  # Try next season
            
            # Find team and get pace
            team_row = df[df["TEAM_ID"] == team_id]
            if not team_row.empty:
                pace = float(team_row["PACE"].iloc[0])
                self._pace_cache[team_id] = pace
                    if season != current_season:
                        # Only log once per team to reduce noise
                        error_key = f"pace_{team_id}_fallback"
                        if error_key not in self._logged_errors:
                            print(f"[OPP] Using {season} pace for team {team_id} (current season {current_season} unavailable)")
                            self._logged_errors.add(error_key)
                return pace
        except Exception as e:
                # Only log error once per team to reduce noise
                error_key = f"pace_{team_id}_{season}"
                if error_key not in self._logged_errors:
                    error_msg = str(e)[:100]
                    print(f"[OPP] Error fetching pace for team {team_id} in {season}: {error_msg}")
                    self._logged_errors.add(error_key)
                continue  # Try next season
        
        # Fallback to league average if all seasons fail
        error_key = f"pace_{team_id}_final"
        if error_key not in self._logged_errors:
            print(f"[OPP] Using league average pace (100.0) for team {team_id} - all seasons failed")
            self._logged_errors.add(error_key)
        return 100.0
    
    def _get_position_defense_rank(self, team_id: int, position: Optional[str]) -> float:
        """Get defensive rank vs specific position (0-100 scale)."""
        # Simplified: would need position-specific defensive stats
        # For now, use overall defensive rating as proxy
        def_rating = self._get_defensive_rating(team_id)
        
        # Convert to 0-100 scale (better defense = higher rank)
        # League average ~115, best ~105, worst ~125
        rank = 100.0 - ((def_rating - 105.0) / 20.0 * 100.0)
        return max(0.0, min(100.0, rank))
    
    def _estimate_blowout_risk(self, team_id: int) -> float:
        """Estimate probability of blowout (simplified)."""
        # Would need team strength metrics
        # For now, return moderate risk
        return 0.2

