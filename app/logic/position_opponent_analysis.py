"""
Position-Based Opponent Analysis
Analyzes how players at the same position perform against a specific opponent.
This helps improve win rate by looking at historical performance patterns.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple
import pandas as pd
from nba_api.stats.static import players
from nba_api.stats.endpoints import playergamelog
from app.data_ingestion.nba_stats import recent_gamelog_stats, find_player_id


class PositionOpponentAnalyzer:
    """
    Analyzes how players at the same position perform against a specific opponent.
    Provides win rate data for position-based prop analysis.
    """
    
    def __init__(self):
        self._position_cache: Dict[str, str] = {}  # player_id -> position
        self._opponent_position_stats_cache: Dict[str, Dict] = {}  # (opponent, position, stat_type) -> stats
    
    def get_player_position(self, player_id: str) -> Optional[str]:
        """Get player position (PG, SG, SF, PF, C)."""
        if player_id in self._position_cache:
            return self._position_cache[player_id]
        
        try:
            all_players = players.get_players()
            for p in all_players:
                if str(p.get("id")) == str(player_id):
                    # NBA API doesn't directly provide position, but we can infer from roster
                    # For now, return None and we'll use a different approach
                    # Position might be in common_player_info endpoint
                    return None
        except Exception:
            pass
        
        return None
    
    def get_position_opponent_performance(
        self,
        opponent_abbrev: str,
        position: str,
        stat_type: str,
        line: float,
        last_n: int = 10
    ) -> Dict:
        """
        Get performance of last N players at same position who faced this opponent.
        Analyzes whether players at this position cleared the line vs this opponent.
        
        This helps improve win rate by looking at historical patterns:
        - If 8/10 point guards cleared 25.5 points vs this team → higher confidence in Over
        - If 2/10 centers cleared 10 rebounds vs this team → lower confidence in Over
        
        Returns:
        {
            "sample_size": int,
            "win_rate": float,  # Percentage who cleared the line (0-1)
            "avg_performance": float,  # Average stat value
            "over_count": int,  # How many cleared the line
            "under_count": int,  # How many didn't clear
            "recent_players": List[str],  # Player names who faced opponent
            "confidence": float  # 0-1, based on sample size
        }
        """
        cache_key = f"{opponent_abbrev}_{position}_{stat_type}_{line}_{last_n}"
        if cache_key in self._opponent_position_stats_cache:
            return self._opponent_position_stats_cache[cache_key]
        
        # TODO: Implement with API-Sports or NBA API
        # This requires:
        # 1. Getting all active players at this position
        # 2. Getting their game logs (last 20 games)
        # 3. Filtering for games vs this opponent
        # 4. For each game, check if stat value >= line (cleared)
        # 5. Calculate win rate: over_count / total_games
        
        # For now, return placeholder
        # Will be implemented when switching to API-Sports
        result = {
            "sample_size": 0,
            "win_rate": 0.5,  # Default 50% (no data)
            "avg_performance": line * 0.98,  # Slightly below line
            "over_count": 0,
            "under_count": 0,
            "recent_players": [],
            "confidence": 0.0  # No data = no confidence
        }
        
        self._opponent_position_stats_cache[cache_key] = result
        return result
    
    def get_player_vs_opponent_history(
        self,
        player_id: str,
        opponent_abbrev: str,
        stat_type: str
    ) -> pd.Series:
        """
        Get player's historical performance against this specific opponent.
        
        Returns:
            Series of stat values from games vs this opponent
        """
        try:
            # Get player's full game log
            gl_df, _ = recent_gamelog_stats(player_id, last_n=100, use_cache_only=True)
            if gl_df is None or len(gl_df) == 0:
                return pd.Series(dtype=float)
            
            # Filter for games vs this opponent
            opponent_upper = opponent_abbrev.upper()
            opponent_games = gl_df[
                gl_df["MATCHUP"].str.contains(opponent_upper, case=False, na=False)
            ]
            
            if len(opponent_games) == 0:
                return pd.Series(dtype=float)
            
            # Extract stat values
            stat_col = self._map_stat_to_column(stat_type)
            if stat_col not in opponent_games.columns:
                return pd.Series(dtype=float)
            
            return opponent_games[stat_col].sort_values(ascending=False)
        except Exception as e:
            print(f"[POSITION] Error getting player vs opponent history: {str(e)[:100]}")
            return pd.Series(dtype=float)
    
    def _map_stat_to_column(self, stat_type: str) -> str:
        """Map stat type to game log column."""
        stat_lower = stat_type.lower()
        if "point" in stat_lower or "pts" in stat_lower:
            return "PTS"
        elif "rebound" in stat_lower or "reb" in stat_lower:
            return "REB"
        elif "assist" in stat_lower or "ast" in stat_lower:
            return "AST"
        elif "turnover" in stat_lower or "tov" in stat_lower:
            return "TOV"
        elif "fantasy" in stat_lower:
            # Fantasy score = PTS + REB*1.2 + AST*1.5 + STL*3 + BLK*3 - TOV
            return "FANTASY"  # Would need to calculate
        elif "pra" in stat_lower or ("point" in stat_lower and "rebound" in stat_lower and "assist" in stat_lower):
            return "PRA"  # Would need to calculate
        else:
            return "PTS"  # Default

