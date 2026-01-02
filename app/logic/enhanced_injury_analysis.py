"""
Enhanced Injury and Rotation Impact Analysis
Analyzes injuries on both teams and calculates usage redistribution, minutes replacement,
and stat opportunity changes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional
from app.data_ingestion.injury_client import InjuryClient
from app.data_ingestion.nba_stats import find_player_id, recent_gamelog_stats


@dataclass
class EnhancedInjuryImpact:
    """Comprehensive injury impact analysis."""
    player_status: str  # "healthy", "questionable", "doubtful", "out"
    teammate_injuries: List[Dict]  # Injured teammates with minutes/usage
    opponent_injuries: List[Dict]  # Injured opponents
    usage_shift: float  # Expected usage change
    minutes_shift: float  # Expected minutes change
    assist_opportunity_shift: float  # Change in assist potential
    rebound_opportunity_shift: float  # Change in rebound potential
    points_opportunity_shift: float  # Change in scoring opportunity


class EnhancedInjuryAnalyzer:
    """Analyzes injury impact with usage redistribution logic."""
    
    def __init__(self):
        self.injury_client = InjuryClient()
        self._usage_redistribution_cache: Dict[str, Dict] = {}
    
    def analyze_injury_impact(
        self,
        player_name: str,
        player_team: Optional[str] = None,
        opponent_team: Optional[str] = None
    ) -> EnhancedInjuryImpact:
        """
        Comprehensive injury impact analysis.
        
        Args:
            player_name: Player name
            player_team: Player's team abbreviation
            opponent_team: Opponent team abbreviation
        
        Returns:
            EnhancedInjuryImpact with all adjustments
        """
        # Get player's injury status
        player_status = self._get_player_status(player_name)
        
        # Get team injuries
        teammate_injuries = []
        opponent_injuries = []
        
        if player_team:
            teammate_injuries = self._get_team_injuries(player_team, exclude_player=player_name)
        
        if opponent_team:
            opponent_injuries = self._get_team_injuries(opponent_team)
        
        # Calculate usage redistribution
        usage_shift, minutes_shift = self._calculate_usage_redistribution(
            player_name, player_team, teammate_injuries
        )
        
        # Calculate opportunity shifts
        assist_shift = self._calculate_assist_opportunity(teammate_injuries, opponent_injuries)
        rebound_shift = self._calculate_rebound_opportunity(teammate_injuries, opponent_injuries)
        points_shift = self._calculate_points_opportunity(teammate_injuries, opponent_injuries)
        
        return EnhancedInjuryImpact(
            player_status=player_status,
            teammate_injuries=teammate_injuries,
            opponent_injuries=opponent_injuries,
            usage_shift=usage_shift,
            minutes_shift=minutes_shift,
            assist_opportunity_shift=assist_shift,
            rebound_opportunity_shift=rebound_shift,
            points_opportunity_shift=points_shift
        )
    
    def _get_player_status(self, player_name: str) -> str:
        """Get player's injury status."""
        try:
            injuries = self.injury_client.get_injuries()
            for inj in injuries:
                if player_name.lower() in inj.get("player", "").lower():
                    status = inj.get("status", "").lower()
                    if "out" in status:
                        return "out"
                    elif "doubtful" in status:
                        return "doubtful"
                    elif "questionable" in status:
                        return "questionable"
                    elif "probable" in status:
                        return "probable"
        except Exception:
            pass
        
        return "healthy"
    
    def _get_team_injuries(
        self,
        team_abbrev: str,
        exclude_player: Optional[str] = None
    ) -> List[Dict]:
        """Get all injuries for a team."""
        try:
            injuries = self.injury_client.get_injuries()
            team_injuries = []
            
            for inj in injuries:
                player = inj.get("player", "")
                team = inj.get("team", "")
                status = inj.get("status", "").lower()
                
                # Match team (simplified - would need team mapping)
                if team_abbrev.upper()[:3] in team.upper() or team.upper() in team_abbrev.upper():
                    if exclude_player and exclude_player.lower() in player.lower():
                        continue
                    
                    # Only include significant injuries
                    if any(s in status for s in ["out", "doubtful"]):
                        team_injuries.append({
                            "player": player,
                            "status": status,
                            "minutes": self._estimate_minutes(player),  # Would fetch from stats
                            "usage": self._estimate_usage(player)  # Would fetch from stats
                        })
            
            return team_injuries
        except Exception:
            return []
    
    def _calculate_usage_redistribution(
        self,
        player_name: str,
        player_team: Optional[str],
        teammate_injuries: List[Dict]
    ) -> Tuple[float, float]:
        """
        Calculate usage and minutes redistribution when teammates are injured.
        
        Logic:
        - Star players (25+ min, high usage) out = significant redistribution
        - Role players out = moderate redistribution
        - Usage redistributed proportionally to remaining players
        """
        usage_shift = 0.0
        minutes_shift = 0.0
        
        if not teammate_injuries:
            return usage_shift, minutes_shift
        
        # Calculate total minutes and usage being redistributed
        total_minutes_lost = sum(inj.get("minutes", 0) for inj in teammate_injuries)
        total_usage_lost = sum(inj.get("usage", 0) for inj in teammate_injuries)
        
        # Estimate player's current role
        player_minutes = self._estimate_minutes(player_name)
        player_usage = self._estimate_usage(player_name)
        
        # Redistribution factor (how much player gets)
        # Players with similar roles get more redistribution
        if player_minutes >= 25 and player_usage >= 0.20:
            # Star player - gets significant share
            redistribution_factor = 0.15  # 15% of lost usage
        elif player_minutes >= 20:
            # Key role player - gets moderate share
            redistribution_factor = 0.10
        else:
            # Bench player - gets smaller share
            redistribution_factor = 0.05
        
        # Calculate shifts
        usage_shift = total_usage_lost * redistribution_factor
        minutes_shift = min(total_minutes_lost * 0.1, 5.0)  # Max +5 minutes
        
        return float(usage_shift), float(minutes_shift)
    
    def _calculate_assist_opportunity(
        self,
        teammate_injuries: List[Dict],
        opponent_injuries: List[Dict]
    ) -> float:
        """Calculate change in assist opportunities."""
        shift = 0.0
        
        # Teammate injuries: if key scorers out, assist opportunities decrease
        # If playmakers out, assist opportunities may increase for others
        for inj in teammate_injuries:
            usage = inj.get("usage", 0)
            if usage > 0.25:  # High usage player out
                shift -= 0.05  # Slight decrease in assist opportunities
            elif usage < 0.15:  # Low usage player out
                shift += 0.02  # Slight increase
        
        # Opponent injuries: if key defenders out, easier assists
        if opponent_injuries:
            shift += 0.03  # Slight increase
        
        return float(max(-0.15, min(0.15, shift)))
    
    def _calculate_rebound_opportunity(
        self,
        teammate_injuries: List[Dict],
        opponent_injuries: List[Dict]
    ) -> float:
        """Calculate change in rebound opportunities."""
        shift = 0.0
        
        # If big men out, more rebounds available
        for inj in teammate_injuries:
            minutes = inj.get("minutes", 0)
            if minutes > 25:  # Significant minutes
                shift += 0.05  # More rebounds available
        
        # Opponent big men out = easier rebounds
        if opponent_injuries:
            shift += 0.03
        
        return float(max(-0.10, min(0.20, shift)))
    
    def _calculate_points_opportunity(
        self,
        teammate_injuries: List[Dict],
        opponent_injuries: List[Dict]
    ) -> float:
        """Calculate change in scoring opportunities."""
        shift = 0.0
        
        # High usage teammates out = more shots available
        for inj in teammate_injuries:
            usage = inj.get("usage", 0)
            if usage > 0.25:
                shift += 0.08  # Significant increase
            elif usage > 0.15:
                shift += 0.04  # Moderate increase
        
        # Opponent defenders out = easier scoring
        if opponent_injuries:
            shift += 0.05
        
        return float(max(-0.10, min(0.25, shift)))
    
    def _estimate_minutes(self, player_name: str) -> float:
        """Estimate player's average minutes (would fetch from stats)."""
        try:
            pid = find_player_id(player_name)
            if pid:
                gl, stats = recent_gamelog_stats(pid, last_n=10, use_cache_only=True)
                if gl is not None and not gl.empty and "MIN" in gl.columns:
                    return float(gl["MIN"].mean())
        except Exception:
            pass
        
        return 25.0  # Default
    
    def _estimate_usage(self, player_name: str) -> float:
        """Estimate player's usage rate (would fetch from advanced stats)."""
        # Simplified: would need advanced stats API
        # Usage rate typically correlates with minutes and scoring
        minutes = self._estimate_minutes(player_name)
        if minutes >= 30:
            return 0.25  # High usage
        elif minutes >= 25:
            return 0.20  # Medium-high
        elif minutes >= 20:
            return 0.15  # Medium
        else:
            return 0.10  # Low

