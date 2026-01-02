"""
Parlay Analysis Module
Analyzes correlation between props and provides parlay recommendations.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict, Tuple
import numpy as np
import pandas as pd


@dataclass
class ParlayLeg:
    """Single leg of a parlay."""
    player_id: str
    player_name: str
    stat_type: str
    line: float
    direction: str  # "OVER" or "UNDER"
    probability: float
    variance: float
    expected_value: float


@dataclass
class ParlayAnalysis:
    """Comprehensive parlay analysis."""
    legs: List[ParlayLeg]
    hit_probability: float
    expected_value: float
    correlation_penalty: float  # 0-1, how much correlation reduces probability
    correlation_factors: List[str]  # Reasons for correlation
    recommendation: str  # "STRONG", "MODERATE", "WEAK", "AVOID"
    diversification_score: float  # 0-1, how diversified the parlay is


class ParlayAnalyzer:
    """Analyzes parlay legs for correlation and provides recommendations."""
    
    def analyze_parlay(self, legs: List[ParlayLeg]) -> ParlayAnalysis:
        """
        Analyze a parlay for correlation and expected value.
        
        Args:
            legs: List of parlay legs
        
        Returns:
            ParlayAnalysis with comprehensive analysis
        """
        if len(legs) < 2:
            return ParlayAnalysis(
                legs=legs,
                hit_probability=0.0,
                expected_value=0.0,
                correlation_penalty=0.0,
                correlation_factors=[],
                recommendation="AVOID",
                diversification_score=0.0
            )
        
        # Calculate base hit probability (assuming independence)
        base_prob = np.prod([leg.probability for leg in legs])
        
        # Calculate correlation penalty
        correlation_penalty, correlation_factors = self._calculate_correlation_penalty(legs)
        
        # Apply correlation penalty
        hit_probability = base_prob * (1.0 - correlation_penalty)
        
        # Calculate expected value
        # PrizePicks payout structure: 2-pick Power = 3x, 3-pick Flex = 6x, etc.
        payout_multiplier = self._get_payout_multiplier(len(legs))
        expected_value = hit_probability * payout_multiplier - (1.0 - hit_probability)
        
        # Calculate diversification score
        diversification_score = self._calculate_diversification(legs)
        
        # Determine recommendation
        recommendation = self._determine_recommendation(
            hit_probability, expected_value, correlation_penalty, diversification_score
        )
        
        return ParlayAnalysis(
            legs=legs,
            hit_probability=float(hit_probability),
            expected_value=float(expected_value),
            correlation_penalty=float(correlation_penalty),
            correlation_factors=correlation_factors,
            recommendation=recommendation,
            diversification_score=float(diversification_score)
        )
    
    def _calculate_correlation_penalty(
        self,
        legs: List[ParlayLeg]
    ) -> Tuple[float, List[str]]:
        """
        Calculate correlation penalty for parlay.
        
        Returns:
            (penalty_factor, reasons)
        """
        penalty = 0.0
        factors = []
        
        # Check for same player
        players = [leg.player_id for leg in legs]
        if len(players) != len(set(players)):
            penalty += 0.15
            factors.append("Multiple props from same player")
        
        # Check for same team
        # (Would need team info in ParlayLeg)
        
        # Check for correlated stats (e.g., Points + PRA)
        stat_types = [leg.stat_type.lower() for leg in legs]
        if "points" in stat_types and any("pra" in s or "pts+rebs+asts" in s for s in stat_types):
            penalty += 0.20
            factors.append("Points and PRA are highly correlated")
        
        if "rebounds" in stat_types and any("pra" in s or "pts+rebs" in s for s in stat_types):
            penalty += 0.15
            factors.append("Rebounds and combined stats are correlated")
        
        if "assists" in stat_types and any("pra" in s or "pts+asts" in s for s in stat_types):
            penalty += 0.15
            factors.append("Assists and combined stats are correlated")
        
        # Check for same game (would need game info)
        # If all legs from same game, add penalty
        
        return min(penalty, 0.5), factors  # Max 50% penalty
    
    def _get_payout_multiplier(self, num_legs: int) -> float:
        """Get PrizePicks payout multiplier for number of legs."""
        # PrizePicks payout structure
        payouts = {
            2: 3.0,  # 2-pick Power
            3: 6.0,  # 3-pick Flex
            4: 10.0,  # 4-pick Flex
            5: 20.0,  # 5-pick Flex
        }
        return payouts.get(num_legs, 1.0)
    
    def get_payout_multiplier(self, num_legs: int) -> float:
        """Public method to get payout multiplier."""
        return self._get_payout_multiplier(num_legs)
    
    def _calculate_diversification(self, legs: List[ParlayLeg]) -> float:
        """Calculate how diversified the parlay is (0-1, higher is better)."""
        score = 1.0
        
        # Penalize same player
        players = [leg.player_id for leg in legs]
        unique_players = len(set(players))
        score *= (unique_players / len(legs))
        
        # Penalize same stat types
        stat_types = [leg.stat_type.lower() for leg in legs]
        unique_stats = len(set(stat_types))
        score *= (unique_stats / len(legs))
        
        return float(max(0.0, min(1.0, score)))
    
    def _determine_recommendation(
        self,
        hit_prob: float,
        ev: float,
        correlation_penalty: float,
        diversification: float
    ) -> str:
        """Determine parlay recommendation."""
        if correlation_penalty > 0.3:
            return "AVOID"
        
        if diversification < 0.5:
            return "WEAK"
        
        if ev < 0:
            return "AVOID"
        
        if ev > 0.10 and hit_prob > 0.15:
            return "STRONG"
        elif ev > 0.05 and hit_prob > 0.10:
            return "MODERATE"
        elif ev > 0:
            return "WEAK"
        else:
            return "AVOID"
    
    def find_best_parlay_candidates(
        self,
        all_props: List[Dict],
        num_legs: int = 3,
        min_prob: float = 0.60,
        min_ev: float = 0.05
    ) -> List[List[ParlayLeg]]:
        """
        Find best parlay combinations from available props.
        
        Args:
            all_props: List of prop dictionaries with probabilities
            num_legs: Number of legs in parlay
            min_prob: Minimum individual leg probability
            min_ev: Minimum individual leg EV
        
        Returns:
            List of recommended parlay combinations
        """
        # Filter props by criteria
        candidates = []
        for prop in all_props:
            prob = prop.get("probabilities", {})
            ev = prop.get("ev", {})
            
            if not prob or not ev:
                continue
            
            best_prob = max(prob.get("over", 0), prob.get("under", 0))
            best_ev = max(ev.get("ev_over", 0), ev.get("ev_under", 0))
            
            if best_prob >= min_prob and best_ev >= min_ev:
                direction = "OVER" if ev.get("ev_over", 0) > ev.get("ev_under", 0) else "UNDER"
                candidates.append(ParlayLeg(
                    player_id=prop.get("playerId", ""),
                    player_name=prop.get("playerName", ""),
                    stat_type=prop.get("statType", ""),
                    line=prop.get("line", 0),
                    direction=direction,
                    probability=best_prob,
                    variance=prop.get("variance_estimate", 1.0),
                    expected_value=best_ev
                ))
        
        # Generate combinations (simplified - would use optimization)
        # For now, return top candidates sorted by EV
        candidates.sort(key=lambda x: x.expected_value, reverse=True)
        
        # Return top combinations (avoiding correlation)
        recommendations = []
        used_players = set()
        
        for leg in candidates[:num_legs * 5]:  # Consider top candidates
            if leg.player_id not in used_players:
                recommendations.append(leg)
                used_players.add(leg.player_id)
                if len(recommendations) >= num_legs:
                    break
        
        if len(recommendations) >= num_legs:
            return [recommendations[:num_legs]]
        
        return []

