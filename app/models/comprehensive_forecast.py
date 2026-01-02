"""
Comprehensive NBA Prop Forecasting Engine
Professional-grade prediction system with Bayesian updating, Monte Carlo simulation,
and multi-window analysis.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd
from scipy.stats import norm, poisson, nbinom, beta
from scipy.optimize import minimize

# Import opponent and injury types from their modules
from app.logic.opponent_analysis import OpponentMetrics
from app.logic.enhanced_injury_analysis import EnhancedInjuryImpact


@dataclass
class DataWindows:
    """All data windows for comprehensive analysis."""
    season_avg: float
    season_games: int
    last_20: pd.Series
    last_10: pd.Series
    last_5: pd.Series
    last_3: pd.Series
    career_vs_opponent: pd.Series
    last_5_vs_opponent: pd.Series
    home_games: pd.Series
    away_games: pd.Series
    b2b_games: pd.Series
    rest_1_day: pd.Series
    rest_2_plus_days: pd.Series


# Use OpponentMetrics from opponent_analysis.py instead of OpponentContext
# Use EnhancedInjuryImpact from enhanced_injury_analysis.py instead of InjuryImpact


@dataclass
class ForecastResult:
    """Comprehensive forecast output."""
    recommended_pick: str  # "OVER", "UNDER", "LEAN_OVER", "LEAN_UNDER", "AVOID"
    true_probability_over: float  # 0-1
    true_probability_under: float  # 0-1
    expected_value_over: float
    expected_value_under: float
    confidence_classification: str  # "HIGH", "MEDIUM", "LOW", "VERY_LOW"
    confidence_score: float  # 0-1, mathematically derived
    key_reasoning: List[str]
    risk_flags: List[str]
    monte_carlo_mean: float
    monte_carlo_std: float
    distribution_type: str
    sample_size: int
    variance_estimate: float


class ComprehensiveForecastEngine:
    """
    Elite NBA prop forecasting engine with Bayesian updating,
    Monte Carlo simulation, and comprehensive data analysis.
    """
    
    def __init__(self):
        self.min_sample_size = 3  # Minimum games for analysis
        
    def load_data_windows(
        self,
        game_log: pd.DataFrame,
        opponent: Optional[str] = None,
        player_team: Optional[str] = None
    ) -> DataWindows:
        """
        Load all required data windows from game log.
        
        Args:
            game_log: DataFrame with columns: PTS, REB, AST, MIN, MATCHUP_ID, GAME_DATE, etc.
            opponent: Opponent team abbreviation
            player_team: Player's team abbreviation
            
        Returns:
            DataWindows with all required series
        """
        if game_log.empty or len(game_log) < 1:
            # Return empty windows
            empty_series = pd.Series(dtype=float)
            return DataWindows(
                season_avg=0.0,
                season_games=0,
                last_20=empty_series,
                last_10=empty_series,
                last_5=empty_series,
                last_3=empty_series,
                career_vs_opponent=empty_series,
                last_5_vs_opponent=empty_series,
                home_games=empty_series,
                away_games=empty_series,
                b2b_games=empty_series,
                rest_1_day=empty_series,
                rest_2_plus_days=empty_series
            )
        
        # Sort by date (most recent first)
        game_log = game_log.sort_values("GAME_DATE", ascending=False).reset_index(drop=True)
        
        # Use provided stat column
        stat_col = stat_column
        
        # Season averages
        season_avg = game_log[stat_col].mean() if stat_col in game_log.columns else 0.0
        season_games = len(game_log)
        
        # Time windows
        last_20 = game_log[stat_col].head(20) if len(game_log) >= 20 else game_log[stat_col]
        last_10 = game_log[stat_col].head(10) if len(game_log) >= 10 else game_log[stat_col]
        last_5 = game_log[stat_col].head(5) if len(game_log) >= 5 else game_log[stat_col]
        last_3 = game_log[stat_col].head(3) if len(game_log) >= 3 else game_log[stat_col]
        
        # Opponent-specific
        career_vs_opponent = pd.Series(dtype=float)
        last_5_vs_opponent = pd.Series(dtype=float)
        if opponent and "MATCHUP_ID" in game_log.columns:
            opp_mask = game_log["MATCHUP_ID"].str.contains(opponent.upper()[:3], case=False, na=False)
            career_vs_opponent = game_log[opp_mask][stat_col] if opp_mask.any() else pd.Series(dtype=float)
            last_5_vs_opponent = career_vs_opponent.head(5) if len(career_vs_opponent) > 0 else pd.Series(dtype=float)
        
        # Home/Away splits
        home_games = pd.Series(dtype=float)
        away_games = pd.Series(dtype=float)
        if "MATCHUP_ID" in game_log.columns:
            home_mask = game_log["MATCHUP_ID"].str.contains("vs.", case=False, na=False)
            away_mask = game_log["MATCHUP_ID"].str.contains("@", case=False, na=False)
            home_games = game_log[home_mask][stat_col] if home_mask.any() else pd.Series(dtype=float)
            away_games = game_log[away_mask][stat_col] if away_mask.any() else pd.Series(dtype=float)
        
        # Back-to-back and rest days (requires GAME_DATE analysis)
        b2b_games = pd.Series(dtype=float)
        rest_1_day = pd.Series(dtype=float)
        rest_2_plus_days = pd.Series(dtype=float)
        if "GAME_DATE" in game_log.columns:
            game_log["GAME_DATE"] = pd.to_datetime(game_log["GAME_DATE"])
            game_log = game_log.sort_values("GAME_DATE", ascending=False)
            rest_days = game_log["GAME_DATE"].diff(-1).dt.days.fillna(2)
            b2b_mask = rest_days == 0
            rest_1_mask = rest_days == 1
            rest_2_plus_mask = rest_days >= 2
            b2b_games = game_log[b2b_mask][stat_col] if b2b_mask.any() else pd.Series(dtype=float)
            rest_1_day = game_log[rest_1_mask][stat_col] if rest_1_mask.any() else pd.Series(dtype=float)
            rest_2_plus_days = game_log[rest_2_plus_mask][stat_col] if rest_2_plus_mask.any() else pd.Series(dtype=float)
        
        return DataWindows(
            season_avg=float(season_avg),
            season_games=season_games,
            last_20=last_20,
            last_10=last_10,
            last_5=last_5,
            last_3=last_3,
            career_vs_opponent=career_vs_opponent,
            last_5_vs_opponent=last_5_vs_opponent,
            home_games=home_games,
            away_games=away_games,
            b2b_games=b2b_games,
            rest_1_day=rest_1_day,
            rest_2_plus_days=rest_2_plus_days
        )
    
    def compute_weighted_baseline(self, windows: DataWindows, stat_type: str) -> Tuple[float, float]:
        """
        Compute weighted baseline projection using all data windows.
        
        Weights:
        - Recent games weighted more heavily
        - Opponent history weighted heavily when available
        - Season average provides stability
        
        Returns:
            (mean, variance)
        """
        weights = {}
        means = {}
        variances = {}
        
        # Season average (stability anchor)
        if windows.season_games >= 10:
            weights["season"] = 0.15
            means["season"] = windows.season_avg
            # Estimate variance from season data
            if len(windows.last_20) > 0:
                variances["season"] = windows.last_20.var(ddof=1) if len(windows.last_20) > 1 else 1.0
        
        # Last 20 games (recent baseline)
        if len(windows.last_20) >= 5:
            weights["last_20"] = 0.20
            means["last_20"] = windows.last_20.mean()
            variances["last_20"] = windows.last_20.var(ddof=1) if len(windows.last_20) > 1 else 1.0
        
        # Last 10 games (recent form)
        if len(windows.last_10) >= 3:
            weights["last_10"] = 0.25
            means["last_10"] = windows.last_10.mean()
            variances["last_10"] = windows.last_10.var(ddof=1) if len(windows.last_10) > 1 else 1.0
        
        # Last 5 games (trend)
        if len(windows.last_5) >= 3:
            weights["last_5"] = 0.20
            means["last_5"] = windows.last_5.mean()
            variances["last_5"] = windows.last_5.var(ddof=1) if len(windows.last_5) > 1 else 1.0
        
        # Last 3 games (hot/cold streak)
        if len(windows.last_3) >= 2:
            weights["last_3"] = 0.10
            means["last_3"] = windows.last_3.mean()
            variances["last_3"] = windows.last_3.var(ddof=1) if len(windows.last_3) > 1 else 1.0
        
        # Opponent history (high weight when available)
        if len(windows.last_5_vs_opponent) >= 2:
            weights["vs_opponent"] = 0.30  # High weight for opponent-specific
            means["vs_opponent"] = windows.last_5_vs_opponent.mean()
            variances["vs_opponent"] = windows.last_5_vs_opponent.var(ddof=1) if len(windows.last_5_vs_opponent) > 1 else 1.0
        elif len(windows.career_vs_opponent) >= 1:
            weights["vs_opponent"] = 0.20
            means["vs_opponent"] = windows.career_vs_opponent.mean()
            variances["vs_opponent"] = windows.career_vs_opponent.var(ddof=1) if len(windows.career_vs_opponent) > 1 else 1.0
        
        # Normalize weights
        total_weight = sum(weights.values())
        if total_weight == 0:
            # Fallback to simple average
            if len(windows.last_10) > 0:
                return float(windows.last_10.mean()), float(max(windows.last_10.var(ddof=1), 1.0))
            return 0.0, 1.0
        
        weights = {k: v / total_weight for k, v in weights.items()}
        
        # Weighted mean
        weighted_mean = sum(weights[k] * means[k] for k in weights.keys())
        
        # Weighted variance (pooled variance)
        weighted_var = sum(weights[k] * variances[k] for k in weights.keys())
        
        return float(weighted_mean), float(max(weighted_var, 0.1))
    
    def apply_opponent_adjustments(
        self,
        baseline_mean: float,
        baseline_var: float,
        opponent_ctx: OpponentMetrics,
        stat_type: str,
        player_vs_opponent_history: Optional[pd.Series] = None,
        position_opponent_performance: Optional[Dict[str, Any]] = None
    ) -> Tuple[float, float]:
        """
        Apply opponent-specific adjustments based on defensive metrics.
        Enhanced with:
        - Player's historical performance vs this opponent (head-to-head)
        - Position-based win rate (how often players at this position clear the line vs opponent)
        
        Returns:
            (adjusted_mean, adjusted_var)
        """
        # Base adjustment factors
        mean_adj = 1.0
        var_adj = 1.0
        
        # 1. Defensive rating adjustment (points allowed per 100)
        # Lower defensive rating = better defense = lower expected stats
        if stat_type.lower() in ["points", "pts"]:
            # League average ~115 points per 100
            # If opponent allows 105 (good defense), reduce by ~8%
            # If opponent allows 125 (bad defense), increase by ~8%
            def_adj = (115.0 - opponent_ctx.defensive_rating) / 115.0 * 0.15  # Max ±15%
            mean_adj *= (1.0 - def_adj)
        
        # 2. Position-specific defense
        # vs_position_rank: 0 = worst, 100 = best
        pos_adj = (50.0 - opponent_ctx.vs_position_rank) / 50.0 * 0.10  # Max ±10%
        mean_adj *= (1.0 + pos_adj)
        
        # 3. Player's head-to-head performance vs opponent (NEW ENHANCEMENT)
        if player_vs_opponent_history is not None and len(player_vs_opponent_history) > 0:
            h2h_mean = float(player_vs_opponent_history.mean())
            h2h_games = len(player_vs_opponent_history)
            
            # If player performs better vs this opponent, increase projection
            # If player performs worse vs this opponent, decrease projection
            if h2h_games >= 3:  # Need at least 3 games for reliable H2H data
                h2h_adj = (h2h_mean - baseline_mean) / baseline_mean * 0.20  # Max ±20%
                mean_adj *= (1.0 + h2h_adj)
                # Reduce variance if we have good H2H data (more confidence)
                var_adj *= 0.95
        
        # 4. Position-based win rate adjustment (NEW ENHANCEMENT)
        # If players at this position consistently clear the line vs this opponent, increase projection
        if position_opponent_performance and position_opponent_performance.get("sample_size", 0) >= 5:
            win_rate = position_opponent_performance.get("win_rate", 0.5)
            sample_size = position_opponent_performance.get("sample_size", 0)
            confidence = min(1.0, sample_size / 10.0)  # More confidence with more samples
            
            # If 70%+ win rate, increase projection by up to 10%
            # If 30%- win rate, decrease projection by up to 10%
            if win_rate > 0.7:
                pos_win_adj = (win_rate - 0.5) * 0.20 * confidence  # Max +10% if 100% win rate
                mean_adj *= (1.0 + pos_win_adj)
            elif win_rate < 0.3:
                pos_win_adj = (0.5 - win_rate) * 0.20 * confidence  # Max -10% if 0% win rate
                mean_adj *= (1.0 - pos_win_adj)
        
        # 5. Pace adjustment
        # League average pace ~100
        pace_adj = (opponent_ctx.pace - 100.0) / 100.0 * 0.10  # Max ±10%
        mean_adj *= (1.0 + pace_adj)
        
        # 6. Home court advantage
        if not opponent_ctx.home_court:
            mean_adj *= 0.97  # Slight reduction for away games
        
        # 7. Blowout risk (reduces variance, may reduce mean if player sits)
        if opponent_ctx.blowout_risk > 0.3:
            var_adj *= (1.0 + opponent_ctx.blowout_risk * 0.2)  # Increase variance
        
        adjusted_mean = baseline_mean * mean_adj
        adjusted_var = baseline_var * var_adj
        
        return float(adjusted_mean), float(max(adjusted_var, 0.1))
    
    def apply_injury_adjustments(
        self,
        baseline_mean: float,
        baseline_var: float,
        injury_impact: EnhancedInjuryImpact,
        stat_type: str
    ) -> Tuple[float, float]:
        """
        Apply injury and rotation impact adjustments.
        
        Returns:
            (adjusted_mean, adjusted_var)
        """
        mean_adj = 1.0
        var_adj = 1.0
        
        # Player's own injury status
        if injury_impact.player_status == "out":
            return 0.0, 0.1  # No production
        elif injury_impact.player_status == "doubtful":
            mean_adj *= 0.3
            var_adj *= 1.5
        elif injury_impact.player_status == "questionable":
            mean_adj *= 0.7
            var_adj *= 1.3
        elif injury_impact.player_status == "probable":
            mean_adj *= 0.95
            var_adj *= 1.1
        
        # Usage shift from teammate injuries
        mean_adj *= (1.0 + injury_impact.usage_shift)
        
        # Minutes shift
        mean_adj *= (1.0 + injury_impact.minutes_shift)
        
        # Stat-specific opportunity shifts
        if stat_type.lower() in ["assists", "asts", "ast"]:
            mean_adj *= (1.0 + injury_impact.assist_opportunity_shift)
        elif stat_type.lower() in ["rebounds", "rebs", "reb"]:
            mean_adj *= (1.0 + injury_impact.rebound_opportunity_shift)
        
        # Increased variance when injuries present
        if len(injury_impact.teammate_injuries) > 0 or len(injury_impact.opponent_injuries) > 0:
            var_adj *= 1.2
        
        adjusted_mean = baseline_mean * mean_adj
        adjusted_var = baseline_var * var_adj
        
        return float(adjusted_mean), float(max(adjusted_var, 0.1))
    
    def monte_carlo_simulation(
        self,
        mean: float,
        std: float,
        distribution: str,
        n_simulations: int = 10000
    ) -> Tuple[float, float, np.ndarray]:
        """
        Run Monte Carlo simulation to estimate probability distribution.
        
        Returns:
            (simulated_mean, simulated_std, samples)
        """
        if distribution == "normal" or distribution == "gaussian":
            samples = np.random.normal(mean, std, n_simulations)
        elif distribution == "poisson":
            # For Poisson, mean = variance
            samples = np.random.poisson(max(mean, 0.1), n_simulations)
        elif distribution == "negbin":
            # Negative binomial: need to estimate parameters
            if std > mean:
                # Overdispersed
                p = mean / (std ** 2)
                r = mean * p / (1 - p)
                samples = np.random.negative_binomial(r, p, n_simulations)
            else:
                # Fallback to Poisson
                samples = np.random.poisson(max(mean, 0.1), n_simulations)
        else:
            # Default to normal
            samples = np.random.normal(mean, std, n_simulations)
        
        # Clip negative values
        samples = np.maximum(samples, 0)
        
        return float(samples.mean()), float(samples.std()), samples
    
    def bayesian_update(
        self,
        prior_mean: float,
        prior_var: float,
        observed_mean: float,
        observed_var: float,
        n_observations: int
    ) -> Tuple[float, float]:
        """
        Bayesian updating of prior distribution with new observations.
        
        Uses conjugate prior for normal distribution.
        
        Returns:
            (posterior_mean, posterior_var)
        """
        if n_observations < 1:
            return prior_mean, prior_var
        
        # Prior precision (inverse variance)
        prior_precision = 1.0 / max(prior_var, 0.1)
        
        # Likelihood precision
        likelihood_precision = n_observations / max(observed_var, 0.1)
        
        # Posterior precision
        posterior_precision = prior_precision + likelihood_precision
        
        # Posterior mean (weighted average)
        posterior_mean = (
            (prior_precision * prior_mean + likelihood_precision * observed_mean) /
            posterior_precision
        )
        
        # Posterior variance
        posterior_var = 1.0 / posterior_precision
        
        return float(posterior_mean), float(max(posterior_var, 0.1))
    
    def forecast(
        self,
        data_windows: DataWindows,
        opponent_ctx: OpponentMetrics,
        injury_impact: EnhancedInjuryImpact,
        stat_type: str,
        line: float,
        player_name: str = "Player",
        payout: float = 1.0,
        player_vs_opponent_history: Optional[pd.Series] = None,
        position_opponent_performance: Optional[Dict] = None
    ) -> ForecastResult:
        """
        Comprehensive forecast for a single prop.
        
        This is the main entry point for the forecasting engine.
        """
        # Step 1: Compute weighted baseline
        baseline_mean, baseline_var = self.compute_weighted_baseline(data_windows, stat_type)
        
        # Step 2: Apply opponent adjustments (with head-to-head and position-based data)
        opp_mean, opp_var = self.apply_opponent_adjustments(
            baseline_mean, baseline_var, opponent_ctx, stat_type,
            player_vs_opponent_history=player_vs_opponent_history,
            position_opponent_performance=position_opponent_performance
        )
        
        # Step 3: Apply injury adjustments
        final_mean, final_var = self.apply_injury_adjustments(
            opp_mean, opp_var, injury_impact, stat_type
        )
        
        # Step 4: Select appropriate distribution
        distribution = self._select_distribution(stat_type, final_mean, final_var)
        
        # Step 5: Monte Carlo simulation
        mc_mean, mc_std, mc_samples = self.monte_carlo_simulation(
            final_mean, np.sqrt(final_var), distribution
        )
        
        # Step 6: Calculate probabilities
        prob_over, prob_under = self._calculate_probabilities(
            final_mean, np.sqrt(final_var), line, distribution, mc_samples
        )
        
        # Debug: Log calculation details
        print(f"[FORECAST] {player_name} {stat_type}: mean={final_mean:.2f}, std={np.sqrt(final_var):.2f}, line={line:.2f}, prob_over={prob_over:.3f}, prob_under={prob_under:.3f}")
        
        # Step 7: Calculate EV
        ev_over = prob_over * payout - (1 - prob_over)
        ev_under = prob_under * payout - (1 - prob_under)
        
        # Debug: Log EV
        print(f"[FORECAST] {player_name} {stat_type}: ev_over={ev_over:.3f}, ev_under={ev_under:.3f}")
        
        # Step 8: Calculate confidence (mathematically derived)
        confidence_score = self._calculate_confidence(
            data_windows, final_var, prob_over, prob_under
        )
        
        # Step 9: Determine recommendation
        recommended_pick = self._determine_recommendation(
            ev_over, ev_under, prob_over, prob_under, confidence_score
        )
        
        # Step 10: Generate detailed reasoning and risk flags
        # Determine direction for explanation
        direction = "OVER" if prob_over > prob_under else "UNDER"
        key_reasoning_text = self._generate_reasoning(
            data_windows, opponent_ctx, injury_impact, final_mean, line,
            player_name=player_name, stat_type=stat_type, direction=direction
        )
        # Convert to list format for backward compatibility
        key_reasoning = [key_reasoning_text] if key_reasoning_text else []
        risk_flags = self._identify_risks(
            data_windows, final_var, confidence_score, injury_impact
        )
        
        return ForecastResult(
            recommended_pick=recommended_pick,
            true_probability_over=float(prob_over),
            true_probability_under=float(prob_under),
            expected_value_over=float(ev_over),
            expected_value_under=float(ev_under),
            confidence_classification=self._classify_confidence(confidence_score),
            confidence_score=float(confidence_score),
            key_reasoning=key_reasoning,
            risk_flags=risk_flags,
            monte_carlo_mean=float(mc_mean),
            monte_carlo_std=float(mc_std),
            distribution_type=distribution,
            sample_size=data_windows.season_games,
            variance_estimate=float(final_var)
        )
    
    def _select_distribution(self, stat_type: str, mean: float, var: float) -> str:
        """Select appropriate probability distribution."""
        stat_lower = stat_type.lower()
        
        # Count stats: Poisson or Negative Binomial
        if any(s in stat_lower for s in ["rebounds", "rebs", "assists", "asts", "steals", "blocks"]):
            if var > mean * 1.2:  # Overdispersed
                return "negbin"
            else:
                return "poisson"
        
        # Continuous stats: Normal
        return "normal"
    
    def _calculate_probabilities(
        self,
        mean: float,
        std: float,
        line: float,
        distribution: str,
        mc_samples: np.ndarray
    ) -> Tuple[float, float]:
        """Calculate Over/Under probabilities."""
        # Ensure std is positive
        std = max(std, 0.1)
        
        # Use analytical calculation for more accurate probabilities
        if distribution == "normal" or distribution == "gaussian":
            from scipy.stats import norm
            try:
                prob_over = float(1.0 - norm.cdf(line, loc=mean, scale=std))
                prob_under = float(norm.cdf(line, loc=mean, scale=std))
            except:
                # Fallback to Monte Carlo if analytical fails
                if len(mc_samples) > 0:
                    prob_over = float(np.mean(mc_samples > line))
                    prob_under = float(np.mean(mc_samples <= line))
                else:
                    prob_over = 0.5
                    prob_under = 0.5
        elif distribution == "poisson":
            from scipy.stats import poisson
            try:
                prob_over = float(1.0 - poisson.cdf(line, mu=mean))
                prob_under = float(poisson.cdf(line, mu=mean))
            except:
                if len(mc_samples) > 0:
                    prob_over = float(np.mean(mc_samples > line))
                    prob_under = float(np.mean(mc_samples <= line))
                else:
                    prob_over = 0.5
                    prob_under = 0.5
        elif distribution == "negbin":
            # For negative binomial, use Monte Carlo (analytical is complex)
            if len(mc_samples) > 0:
                prob_over = float(np.mean(mc_samples > line))
                prob_under = float(np.mean(mc_samples <= line))
            else:
                # Fallback to normal approximation
                from scipy.stats import norm
                prob_over = float(1.0 - norm.cdf(line, loc=mean, scale=std))
                prob_under = float(norm.cdf(line, loc=mean, scale=std))
        else:
            # Default: use Monte Carlo or analytical normal
            if len(mc_samples) > 0:
                prob_over = float(np.mean(mc_samples > line))
                prob_under = float(np.mean(mc_samples <= line))
            else:
                from scipy.stats import norm
                prob_over = float(1.0 - norm.cdf(line, loc=mean, scale=std))
                prob_under = float(norm.cdf(line, loc=mean, scale=std))
        
        # Apply minimal smoothing to prevent extremes (but allow more range)
        prob_over = max(0.05, min(0.95, prob_over))
        prob_under = max(0.05, min(0.95, prob_under))
        
        # Normalize to ensure they sum to 1.0
        total = prob_over + prob_under
        if total > 0:
            prob_over /= total
            prob_under /= total
        else:
            prob_over = 0.5
            prob_under = 0.5
        
        return prob_over, prob_under
    
    def _calculate_confidence(
        self,
        data_windows: DataWindows,
        variance: float,
        prob_over: float,
        prob_under: float
    ) -> float:
        """Calculate mathematically derived confidence score."""
        # Sample size factor
        sample_factor = min(data_windows.season_games / 30.0, 1.0)
        
        # Variance factor (lower variance = higher confidence)
        variance_factor = max(0.0, 1.0 - min(variance / 20.0, 1.0))
        
        # Probability certainty (distance from 50/50)
        certainty = abs(prob_over - 0.5) * 2
        
        # Data quality (more windows available = higher confidence)
        windows_available = sum([
            len(data_windows.last_20) >= 5,
            len(data_windows.last_10) >= 3,
            len(data_windows.last_5) >= 3,
            len(data_windows.career_vs_opponent) >= 1
        ])
        windows_factor = windows_available / 4.0
        
        # Weighted combination
        confidence = (
            0.3 * sample_factor +
            0.25 * variance_factor +
            0.25 * certainty +
            0.2 * windows_factor
        )
        
        return float(max(0.0, min(1.0, confidence)))
    
    def _determine_recommendation(
        self,
        ev_over: float,
        ev_under: float,
        prob_over: float,
        prob_under: float,
        confidence: float
    ) -> str:
        """Determine recommended pick."""
        best_ev = max(ev_over, ev_under)
        best_prob = prob_over if ev_over > ev_under else prob_under
        
        if confidence < 0.4:
            return "AVOID"
        
        if best_ev < 0:
            return "AVOID"
        
        if best_ev > 0.05 and confidence > 0.7 and best_prob > 0.65:
            return "OVER" if ev_over > ev_under else "UNDER"
        elif best_ev > 0.02 and confidence > 0.6:
            return "LEAN_OVER" if ev_over > ev_under else "LEAN_UNDER"
        elif best_ev > 0:
            return "LEAN_OVER" if ev_over > ev_under else "LEAN_UNDER"
        else:
            return "AVOID"
    
    def _classify_confidence(self, score: float) -> str:
        """Classify confidence level."""
        if score >= 0.75:
            return "HIGH"
        elif score >= 0.6:
            return "MEDIUM"
        elif score >= 0.4:
            return "LOW"
        else:
            return "VERY_LOW"
    
    def _generate_reasoning(
        self,
        data_windows: DataWindows,
        opponent_ctx: OpponentMetrics,
        injury_impact: EnhancedInjuryImpact,
        projection: float,
        line: float,
        player_name: str,
        stat_type: str,
        direction: str  # "OVER" or "UNDER"
    ) -> str:
        """
        Generate short, 4-sentence explanation.
        """
        sentences = []
        
        # Sentence 1: Last 5 games performance
        if len(data_windows.last_5) >= 3:
            last_5_values = data_windows.last_5.tolist()
            last_5_avg = data_windows.last_5.mean()
            hits_over = sum(1 for v in last_5_values if v > line)
            hits_under = sum(1 for v in last_5_values if v <= line)
            
            if direction == "OVER":
                sentences.append(f"In the past 5 games, {player_name} has hit over {line:.1f} {stat_type.lower()} in {hits_over} out of {len(last_5_values)} games, averaging {last_5_avg:.1f} per game.")
            else:  # UNDER
                sentences.append(f"In the past 5 games, {player_name} has stayed under {line:.1f} {stat_type.lower()} in {hits_under} out of {len(last_5_values)} games, averaging {last_5_avg:.1f} per game.")
        else:
            sentences.append(f"{player_name} has a {stat_type.lower()} line of {line:.1f}.")
        
        # Sentence 2: Opponent history (if available) or season average
        if len(data_windows.last_5_vs_opponent) >= 2:
            opp_values = data_windows.last_5_vs_opponent.tolist()
            opp_avg = data_windows.last_5_vs_opponent.mean()
            opp_hits_over = sum(1 for v in opp_values if v > line)
            if direction == "OVER":
                sentences.append(f"Against this opponent, {player_name} has exceeded {line:.1f} {stat_type.lower()} in {opp_hits_over} out of {len(opp_values)} recent matchups, averaging {opp_avg:.1f} in those games.")
            else:
                opp_hits_under = sum(1 for v in opp_values if v <= line)
                sentences.append(f"Against this opponent, {player_name} has stayed under {line:.1f} {stat_type.lower()} in {opp_hits_under} out of {len(opp_values)} recent matchups, averaging {opp_avg:.1f} in those games.")
        elif data_windows.season_games >= 10:
            sentences.append(f"Over the course of this season, {player_name} has averaged {data_windows.season_avg:.1f} {stat_type.lower()} per game across {data_windows.season_games} games.")
        
        # Sentence 3: Recent trend (last 3 games)
        if len(data_windows.last_3) >= 2:
            last_3_avg = data_windows.last_3.mean()
            if direction == "OVER":
                if last_3_avg > line * 1.1:
                    sentences.append(f"{player_name} has been on a hot streak recently, averaging {last_3_avg:.1f} {stat_type.lower()} in the last 3 games.")
                elif last_3_avg < line * 0.9:
                    sentences.append(f"However, {player_name} has been in a cold streak, averaging only {last_3_avg:.1f} {stat_type.lower()} in the last 3 games.")
                else:
                    sentences.append(f"Recent form shows {player_name} averaging {last_3_avg:.1f} {stat_type.lower()} in the last 3 games.")
            else:  # UNDER
                if last_3_avg < line * 0.9:
                    sentences.append(f"{player_name} has been performing below this line recently, averaging {last_3_avg:.1f} {stat_type.lower()} in the last 3 games.")
                else:
                    sentences.append(f"Recent form shows {player_name} averaging {last_3_avg:.1f} {stat_type.lower()} in the last 3 games.")
        
        # Sentence 4: Projection
        if projection > line * 1.1:
            sentences.append(f"The model projects {player_name} to finish with approximately {projection:.1f} {stat_type.lower()}, which is significantly above the line of {line:.1f}, supporting the {direction.lower()} pick.")
        elif projection < line * 0.9:
            sentences.append(f"The model projects {player_name} to finish with approximately {projection:.1f} {stat_type.lower()}, which is significantly below the line of {line:.1f}, supporting the {direction.lower()} pick.")
        else:
            sentences.append(f"The model projects {player_name} to finish with approximately {projection:.1f} {stat_type.lower()}, which is close to the line of {line:.1f}.")
        
        # Return exactly 4 sentences (or fewer if we don't have enough data)
        return " ".join(sentences[:4])
    
    def _identify_risks(
        self,
        data_windows: DataWindows,
        variance: float,
        confidence: float,
        injury_impact: EnhancedInjuryImpact
    ) -> List[str]:
        """Identify risk flags."""
        risks = []
        
        if data_windows.season_games < 10:
            risks.append(f"Limited sample size ({data_windows.season_games} games)")
        
        if variance > 20:
            risks.append("High variance - inconsistent performance")
        
        if confidence < 0.5:
            risks.append("Low confidence score - high uncertainty")
        
        if len(injury_impact.teammate_injuries) > 0:
            risks.append("Teammate injuries may affect rotation")
        
        if injury_impact.player_status in ["questionable", "doubtful"]:
            risks.append(f"Player injury status: {injury_impact.player_status}")
        
        if len(data_windows.last_3) >= 2:
            recent_trend = data_windows.last_3.mean()
            baseline = data_windows.last_10.mean() if len(data_windows.last_10) > 0 else recent_trend
            if abs(recent_trend - baseline) > baseline * 0.3:
                risks.append("Recent trend differs significantly from baseline")
        
        return risks

