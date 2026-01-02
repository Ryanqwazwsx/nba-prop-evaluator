"""
Elite professional NBA analytics and quantitative modeling system for PrizePicks prop evaluation.

Core Philosophy:
- Last 10 games: Establish stable true baseline and variance range
- Last 5 games: Detect role changes, usage shifts, and short-term performance trends
- Never overreact to streaks. Always anchor to mathematical reality.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple, List
import numpy as np
import pandas as pd
from scipy import stats as scipy_stats


@dataclass
class DualPeriodAnalysis:
    """Analysis results from both Last 10 (baseline) and Last 5 (trends) periods."""
    # Last 10 games (baseline)
    baseline_mean: float
    baseline_std: float
    baseline_variance: float
    baseline_sample_size: int
    
    # Last 5 games (recent trends)
    recent_mean: float
    recent_std: float
    recent_variance: float
    recent_sample_size: int
    
    # Conflict detection
    has_conflict: bool
    conflict_magnitude: float  # 0-1, how different are the periods
    conflict_reason: str  # Why they differ
    
    # Role/usage analysis
    minutes_trend: str  # "increasing", "decreasing", "stable"
    minutes_change_pct: float
    usage_trend: str
    usage_change_pct: float
    
    # Final blended projection
    blended_mean: float
    blended_variance: float
    confidence: float  # Realistic 0-1 confidence score
    weighting_applied: Dict[str, float]  # How we weighted each period


class DualPeriodProjectionModel:
    """
    Professional dual-period projection system for PrizePicks prop evaluation.
    
    Uses Last 10 games for baseline stability and Last 5 games for trend detection.
    Automatically detects conflicts and resolves them with mathematical rigor.
    """
    
    # Stat type classifications for weighting
    STABLE_STATS = ["rebounds", "rebs", "reb", "minutes", "pra", "pts+rebs+asts"]
    VOLATILE_STATS = ["points", "pts", "assists", "asts", "ast", "3pt", "3-pt", "3ptm", "steals", "stl", "blocks", "blk"]
    
    def __init__(self):
        pass
    
    def classify_stat_type(self, stat_type: str) -> str:
        """Classify stat as stable or volatile for weighting purposes."""
        stat_lower = stat_type.lower()
        if any(s in stat_lower for s in self.STABLE_STATS):
            return "stable"
        elif any(s in stat_lower for s in self.VOLATILE_STATS):
            return "volatile"
        else:
            # Default to stable for combined stats
            if "+" in stat_lower or "combined" in stat_lower:
                return "stable"
            return "volatile"  # Conservative default
    
    def analyze_dual_periods(
        self,
        history_10: pd.Series,
        history_5: pd.Series,
        stat_type: str,
    ) -> DualPeriodAnalysis:
        """
        Analyze both Last 10 and Last 5 periods, detect conflicts, and produce blended projection.
        
        Args:
            history_10: Last 10 games data
            history_5: Last 5 games data (should be subset of history_10)
            stat_type: Type of stat being analyzed
        
        Returns:
            DualPeriodAnalysis with comprehensive analysis
        """
        # Compute baseline (Last 10)
        baseline_mean = float(history_10.mean())
        baseline_std = float(history_10.std())
        baseline_variance = float(history_10.var())
        baseline_sample_size = len(history_10)
        
        # Compute recent trend (Last 5)
        recent_mean = float(history_5.mean())
        recent_std = float(history_5.std())
        recent_variance = float(history_5.var())
        recent_sample_size = len(history_5)
        
        # Detect conflict between periods
        conflict_result = self._detect_conflict(
            baseline_mean, baseline_std, baseline_sample_size,
            recent_mean, recent_std, recent_sample_size,
            stat_type
        )
        
        # Analyze role/usage changes
        role_analysis = self._analyze_role_changes(history_10, history_5)
        
        # Determine weighting based on stat type and conflict
        stat_class = self.classify_stat_type(stat_type)
        weighting = self._determine_weighting(
            stat_class,
            conflict_result["has_conflict"],
            conflict_result["magnitude"],
            role_analysis
        )
        
        # Compute blended projection
        blended_mean = (
            weighting["baseline"] * baseline_mean +
            weighting["recent"] * recent_mean
        )
        
        # Blended variance (weighted, but increase if conflict exists)
        blended_variance = (
            weighting["baseline"] * baseline_variance +
            weighting["recent"] * recent_variance
        )
        if conflict_result["has_conflict"]:
            # Increase variance when periods conflict (more uncertainty)
            blended_variance *= (1.0 + 0.3 * conflict_result["magnitude"])
        
        # Compute realistic confidence score
        confidence = self._compute_confidence(
            baseline_sample_size,
            recent_sample_size,
            baseline_std,
            recent_std,
            conflict_result["has_conflict"],
            conflict_result["magnitude"],
            role_analysis
        )
        
        return DualPeriodAnalysis(
            baseline_mean=baseline_mean,
            baseline_std=baseline_std,
            baseline_variance=baseline_variance,
            baseline_sample_size=baseline_sample_size,
            recent_mean=recent_mean,
            recent_std=recent_std,
            recent_variance=recent_variance,
            recent_sample_size=recent_sample_size,
            has_conflict=conflict_result["has_conflict"],
            conflict_magnitude=conflict_result["magnitude"],
            conflict_reason=conflict_result["reason"],
            minutes_trend=role_analysis["minutes_trend"],
            minutes_change_pct=role_analysis["minutes_change_pct"],
            usage_trend=role_analysis["usage_trend"],
            usage_change_pct=role_analysis["usage_change_pct"],
            blended_mean=blended_mean,
            blended_variance=blended_variance,
            confidence=confidence,
            weighting_applied=weighting,
        )
    
    def _detect_conflict(
        self,
        baseline_mean: float,
        baseline_std: float,
        baseline_n: int,
        recent_mean: float,
        recent_std: float,
        recent_n: int,
        stat_type: str,
    ) -> Dict:
        """
        Detect if Last 5 and Last 10 periods conflict significantly.
        
        Uses statistical tests to determine if the difference is meaningful.
        """
        # Compute difference in means
        mean_diff = abs(recent_mean - baseline_mean)
        mean_diff_pct = mean_diff / (baseline_mean + 1e-6)  # Avoid division by zero
        
        # Statistical significance test (t-test for difference in means)
        # Pooled standard error
        pooled_se = np.sqrt(
            (baseline_std ** 2 / baseline_n) +
            (recent_std ** 2 / recent_n)
        )
        
        if pooled_se < 1e-6:
            # No variance, periods are identical
            return {
                "has_conflict": False,
                "magnitude": 0.0,
                "reason": "Periods are statistically identical"
            }
        
        # t-statistic
        t_stat = mean_diff / pooled_se
        
        # Degrees of freedom (conservative estimate)
        df = min(baseline_n, recent_n) - 1
        
        # p-value (two-tailed test)
        if df > 0:
            p_value = 2 * (1 - scipy_stats.t.cdf(abs(t_stat), df))
        else:
            p_value = 1.0
        
        # Determine if conflict exists
        # Conflict if: significant difference (p < 0.1) AND meaningful magnitude (>10% change)
        has_conflict = (p_value < 0.1) and (mean_diff_pct > 0.10)
        
        # Magnitude of conflict (0-1)
        magnitude = min(1.0, mean_diff_pct * 2.0)  # Scale so 50% change = 1.0
        
        # Reason for conflict
        if has_conflict:
            direction = "increased" if recent_mean > baseline_mean else "decreased"
            reason = f"Recent {direction} by {mean_diff_pct*100:.1f}% (p={p_value:.3f})"
        else:
            reason = "No significant conflict detected"
        
        return {
            "has_conflict": has_conflict,
            "magnitude": magnitude,
            "reason": reason
        }
    
    def _analyze_role_changes(
        self,
        history_10: pd.Series,
        history_5: pd.Series,
    ) -> Dict:
        """
        Analyze role changes by comparing periods.
        
        Note: This is a simplified version. In production, you'd want actual
        minutes and usage data from game logs.
        """
        # For now, we'll infer role changes from output variance
        # Higher variance in recent period suggests role instability
        
        baseline_cv = history_10.std() / (history_10.mean() + 1e-6)
        recent_cv = history_5.std() / (history_5.mean() + 1e-6)
        
        # If recent period has much higher variance, role might be unstable
        if recent_cv > baseline_cv * 1.5:
            minutes_trend = "unstable"
            usage_trend = "unstable"
        elif history_5.mean() > history_10.mean() * 1.15:
            minutes_trend = "increasing"
            usage_trend = "increasing"
        elif history_5.mean() < history_10.mean() * 0.85:
            minutes_trend = "decreasing"
            usage_trend = "decreasing"
        else:
            minutes_trend = "stable"
            usage_trend = "stable"
        
        minutes_change_pct = ((history_5.mean() - history_10.mean()) / (history_10.mean() + 1e-6)) * 100
        usage_change_pct = minutes_change_pct  # Simplified: assume usage tracks with output
        
        return {
            "minutes_trend": minutes_trend,
            "minutes_change_pct": minutes_change_pct,
            "usage_trend": usage_trend,
            "usage_change_pct": usage_change_pct,
        }
    
    def _determine_weighting(
        self,
        stat_class: str,
        has_conflict: bool,
        conflict_magnitude: float,
        role_analysis: Dict,
    ) -> Dict[str, float]:
        """
        Determine how to weight Last 10 vs Last 5 based on stat type and conflict.
        
        Returns:
            Dict with "baseline" and "recent" weights (should sum to 1.0)
        """
        # Base weights by stat type
        if stat_class == "stable":
            # Stable props: emphasize Last 10 but adjust with Last 5
            base_baseline = 0.65
            base_recent = 0.35
        else:  # volatile
            # Volatile props: emphasize Last 5 but anchor to Last 10
            base_baseline = 0.45
            base_recent = 0.55
        
        # Adjust if conflict exists
        if has_conflict:
            # When periods conflict, increase recent weight (role change detected)
            # But never ignore baseline completely
            conflict_adjustment = 0.15 * conflict_magnitude
            base_recent = min(0.75, base_recent + conflict_adjustment)
            base_baseline = 1.0 - base_recent
        
        # Adjust for role changes
        if role_analysis["minutes_trend"] == "increasing":
            # Recent increase suggests role expansion
            base_recent = min(0.70, base_recent + 0.10)
            base_baseline = 1.0 - base_recent
        elif role_analysis["minutes_trend"] == "decreasing":
            # Recent decrease suggests role reduction
            base_baseline = min(0.75, base_baseline + 0.10)
            base_recent = 1.0 - base_baseline
        
        # Normalize to ensure they sum to 1.0
        total = base_baseline + base_recent
        if total > 0:
            base_baseline = base_baseline / total
            base_recent = base_recent / total
        else:
            base_baseline = 0.5
            base_recent = 0.5
        
        return {
            "baseline": float(base_baseline),
            "recent": float(base_recent),
        }
    
    def _compute_confidence(
        self,
        baseline_n: int,
        recent_n: int,
        baseline_std: float,
        recent_std: float,
        has_conflict: bool,
        conflict_magnitude: float,
        role_analysis: Dict,
    ) -> float:
        """
        Compute realistic confidence score (0-1).
        
        Factors:
        - Sample sizes (more data = higher confidence)
        - Variance (lower variance = higher confidence)
        - Conflict (conflicts reduce confidence)
        - Role stability (unstable roles reduce confidence)
        """
        # Base confidence from sample sizes
        sample_confidence = min(1.0, (baseline_n / 10.0) * 0.4 + (recent_n / 5.0) * 0.2)
        
        # Variance factor (lower variance = higher confidence)
        # Use coefficient of variation
        baseline_cv = baseline_std / (baseline_n + 1e-6)
        recent_cv = recent_std / (recent_n + 1e-6)
        avg_cv = (baseline_cv + recent_cv) / 2.0
        
        # Lower CV = higher confidence (but cap the impact)
        variance_confidence = max(0.3, 1.0 - min(1.0, avg_cv * 2.0))
        
        # Conflict penalty
        conflict_penalty = 1.0 - (0.2 * conflict_magnitude) if has_conflict else 1.0
        
        # Role stability factor
        if role_analysis["minutes_trend"] == "unstable":
            stability_factor = 0.7
        elif role_analysis["minutes_trend"] in ["increasing", "decreasing"]:
            stability_factor = 0.85
        else:
            stability_factor = 1.0
        
        # Combine factors
        confidence = (
            sample_confidence * 0.4 +
            variance_confidence * 0.3 +
            (conflict_penalty * stability_factor) * 0.3
        )
        
        # Cap at realistic maximum (never claim 100% confidence)
        confidence = min(0.85, max(0.3, confidence))
        
        return float(confidence)

