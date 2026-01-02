from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple
import numpy as np
import pandas as pd
from scipy.stats import nbinom, norm, poisson


COUNT_STATS = {"rebounds", "rebs", "reb", "assists", "asts", "ast", "steals", "stl", "blocks", "blk", "turnovers", "tov"}
CONTINUOUS_STATS = {"points", "pts", "pra", "pts+rebs+asts", "pts+rebs", "pts+asts", "rebs+asts", "fantasy score"}


@dataclass
class StatContext:
    pace: float = 100.0
    opponent_defense_percentile: float = 50.0  # 0-100, higher = better defense
    minutes: float = 32.0
    minutes_volatility: float = 0.0  # Standard deviation of recent minutes
    injury_usage_shift: float = 0.0  # Usage change due to injuries (0 = no change)
    home: bool = True
    rest_days: int = 1
    # Metadata
    player_avg_minutes: float = 32.0  # For injury impact calculation
    missing_player_minutes: float = 0.0  # Minutes of injured teammate


class StatDistributionModel:
    """
    Enhanced distribution-based probability model with improved distribution selection
    and realistic contextual adjustments.
    """

    def __init__(self, short_weight: float = 0.6, long_weight: float = 0.4):
        self.short_weight = short_weight
        self.long_weight = long_weight
        self._distribution_cache: Dict[str, str] = {}  # Cache best distribution per player/stat

    def _weighted_mean_var(self, history: pd.Series) -> Dict[str, float]:
        """Compute weighted mean and variance from historical data."""
        if history.empty or len(history) < 3:
            return {"mean": 0.0, "var": 1.0, "sample_size": 0}
        
        n = len(history)
        short = history.tail(min(5, n))
        long = history
        
        mean = self.short_weight * short.mean() + self.long_weight * long.mean()
        var = self.short_weight * short.var(ddof=0) + self.long_weight * long.var(ddof=0)
        
        # Ensure variance is positive and reasonable
        var = max(var, 1e-3)
        
        return {
            "mean": float(mean),
            "var": float(var),
            "sample_size": n,
            "short_mean": float(short.mean()),
            "long_mean": float(long.mean()),
        }

    def _select_best_distribution(self, mean: float, var: float, stat: str) -> str:
        """
        Dynamically select best distribution based on stat type and variance characteristics.
        
        Returns: "gaussian", "negbin", "poisson", or "synthetic"
        """
        stat_lower = stat.lower()
        
        # Points can use Gaussian or test for Skellam (for now, use Gaussian)
        if stat_lower in ["points", "pts"]:
            return "gaussian"
        
        # Count stats: prefer Negative Binomial if overdispersed
        if any(cs in stat_lower for cs in COUNT_STATS):
            if var > mean * 1.1:  # Overdispersed
                return "negbin"
            elif mean > 0:
                return "poisson"
            else:
                return "gaussian"  # Fallback
        
        # Combined stats (PRA, etc.) use Gaussian
        if any(cs in stat_lower for cs in CONTINUOUS_STATS):
            return "gaussian"
        
        # Default to Gaussian
        return "gaussian"

    def _adjust_for_context(
        self, mean: float, var: float, ctx: StatContext
    ) -> Dict[str, float]:
        """
        Apply contextual adjustments with capped multipliers for realism.
        
        All adjustments are capped to prevent exaggerated probabilities.
        """
        # Pace adjustment: cap between 0.9 - 1.1
        pace_adj = max(0.9, min(1.1, ctx.pace / 100.0))
        
        # Defense adjustment: use percentile-based z-score instead of naive rank
        # Percentile 0-100, convert to multiplier (50th percentile = 1.0)
        defense_z = (ctx.opponent_defense_percentile - 50.0) / 25.0  # Scale to roughly -2 to +2
        defense_adj = 1.0 - (defense_z * 0.05)  # Max ±10% adjustment
        defense_adj = max(0.9, min(1.1, defense_adj))
        
        # Minutes adjustment: use rolling trend, penalize volatility
        minutes_base = ctx.minutes / 32.0
        volatility_penalty = max(0.0, 1.0 - (ctx.minutes_volatility / 10.0))
        minutes_adj = minutes_base * volatility_penalty
        minutes_adj = max(0.85, min(1.15, minutes_adj))  # Cap at ±15%
        
        # Home/Away: reduced to max +2%
        home_adj = 1.02 if ctx.home else 0.98
        
        # Rest factor: cap at ±2%
        if ctx.rest_days >= 2:
            rest_adj = 1.02
        elif ctx.rest_days == 0:
            rest_adj = 0.98
        else:
            rest_adj = 1.0
        
        # Injury usage shift: only apply if meaningful
        # Only boost if missing player normally plays 25+ min and roles overlap
        if ctx.missing_player_minutes >= 25.0 and ctx.injury_usage_shift > 0:
            usage_adj = 1.0 + min(ctx.injury_usage_shift, 0.08)  # Cap at +8%
        else:
            usage_adj = 1.0
        
        # Combine all adjustments
        scale = pace_adj * defense_adj * minutes_adj * home_adj * rest_adj * usage_adj
        
        # Log adjustments for transparency
        adjustments = {
            "pace": float(pace_adj),
            "defense": float(defense_adj),
            "minutes": float(minutes_adj),
            "home": float(home_adj),
            "rest": float(rest_adj),
            "injury_usage": float(usage_adj),
            "total_scale": float(scale),
        }
        
        return {
            "mean": mean * scale,
            "var": var * (scale ** 2),  # Variance scales with square of mean
            "adjustments": adjustments,
        }

    def _prob_poisson(self, lam: float, line: float) -> Dict[str, float]:
        """Poisson distribution probability."""
        lam = max(lam, 1e-3)
        p_over = 1 - poisson.cdf(line, lam)
        p_under = poisson.cdf(line - 1e-6, lam)  # Slightly below line for under
        return {"over": float(p_over), "under": float(p_under)}

    def _prob_negbin(self, mean: float, var: float, line: float) -> Dict[str, float]:
        """Negative Binomial distribution probability (for overdispersed count data)."""
        if var <= mean:
            return self._prob_poisson(mean, line)
        
        # Fit Negative Binomial parameters
        p = mean / var
        r = mean * p / (1 - p)
        
        # Ensure parameters are valid
        r = max(r, 0.1)
        p = max(0.01, min(0.99, p))
        
        p_over = 1 - nbinom.cdf(line, r, p)
        p_under = nbinom.cdf(line - 1e-6, r, p)
        return {"over": float(p_over), "under": float(p_under)}

    def _prob_normal(self, mean: float, var: float, line: float) -> Dict[str, float]:
        """Gaussian (Normal) distribution probability."""
        sd = np.sqrt(max(var, 1e-3))
        p_over = 1 - norm.cdf(line, loc=mean, scale=sd)
        p_under = norm.cdf(line, loc=mean, scale=sd)
        return {"over": float(p_over), "under": float(p_under)}

    def probability(
        self, history_df: pd.DataFrame, line: float, stat: str, ctx: StatContext
    ) -> Dict[str, float]:
        """
        Compute probability with enhanced distribution selection and context adjustments.
        
        Returns probabilities with metadata about distribution used and adjustments applied.
        """
        series = history_df.get("value", pd.Series(dtype=float))
        
        if series.empty or len(series) < 3:
            # Fallback to synthetic
            return {
                "over": 0.5,
                "under": 0.5,
                "distribution_type": "synthetic",
                "sample_size": 0,
                "mean": line * 0.98,
                "var": (line * 0.15) ** 2,
            }
        
        # Compute weighted statistics
        base_stats = self._weighted_mean_var(series)
        mean = base_stats["mean"]
        var = base_stats["var"]
        sample_size = base_stats["sample_size"]
        
        # Apply contextual adjustments
        adjusted = self._adjust_for_context(mean, var, ctx)
        adjusted_mean = adjusted["mean"]
        adjusted_var = adjusted["var"]
        adjustments = adjusted["adjustments"]
        
        # Select best distribution
        dist_type = self._select_best_distribution(adjusted_mean, adjusted_var, stat)
        
        # Compute probabilities based on distribution
        if dist_type == "negbin":
            probs = self._prob_negbin(adjusted_mean, adjusted_var, line)
        elif dist_type == "poisson":
            probs = self._prob_poisson(adjusted_mean, line)
        else:  # gaussian or default
            probs = self._prob_normal(adjusted_mean, adjusted_var, line)
        
        # Apply minimal smoothing only for extreme values (not artificial clamping)
        if probs["over"] > 0.98:
            probs["over"] = 0.98
            probs["under"] = 0.02
        elif probs["under"] > 0.98:
            probs["under"] = 0.98
            probs["over"] = 0.02
        elif probs["over"] < 0.02:
            probs["over"] = 0.02
            probs["under"] = 0.98
        elif probs["under"] < 0.02:
            probs["under"] = 0.02
            probs["over"] = 0.98
        
        # Normalize to sum to 1.0
        total = probs["over"] + probs["under"]
        if total > 0:
            probs["over"] = probs["over"] / total
            probs["under"] = probs["under"] / total
        else:
            probs["over"] = 0.5
            probs["under"] = 0.5
        
        # Ensure all values are finite
        def safe_float(value, default=0.0, min_val=-1e6, max_val=1e6):
            """Ensure float is finite and within bounds."""
            if not isinstance(value, (int, float)) or not np.isfinite(value):
                return default
            return float(max(min_val, min(max_val, float(value))))
        
        # Sanitize adjustments dict
        safe_adjustments = {}
        for key, val in adjustments.items():
            safe_adjustments[key] = safe_float(val, default=1.0, min_val=0.1, max_val=10.0)
        
        return {
            "over": safe_float(probs["over"], default=0.5, min_val=0.0, max_val=1.0),
            "under": safe_float(probs["under"], default=0.5, min_val=0.0, max_val=1.0),
            "distribution_type": dist_type,
            "sample_size": int(sample_size),
            "mean": safe_float(adjusted_mean, default=line),
            "var": safe_float(adjusted_var, default=1.0, min_val=0.0),
            "base_mean": safe_float(mean, default=line),
            "base_var": safe_float(var, default=1.0, min_val=0.0),
            "adjustments": safe_adjustments,
        }
