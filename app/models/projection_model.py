from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


FEATURES = [
    "rolling_avg",
    "weighted_form",
    "usage_rate",
    "minutes",
    "team_pace",
    "opp_defense_rank",
    "vegas_implied",
    "spread",
    "injury_synergy",
]


@dataclass
class ProjectionResult:
    mean: float
    variance: float
    confidence: float  # 0-1 confidence score
    stability_score: float  # 0-1 stability of projection
    model_type: str  # "trained", "heuristic", "fallback"


class ProjectionModel:
    """
    Enhanced regression-based projector with stability checks and confidence scoring.
    
    Automatically switches to heuristic mode if model confidence is weak.
    """

    def __init__(self):
        self.model: Optional[LinearRegression] = None
        self._is_trained = False
        self._training_r2: Optional[float] = None

    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """Train the model and record R² score for confidence assessment."""
        if X.empty or len(X) < 10:
            self._is_trained = False
            return
        
        Xf = X[FEATURES].fillna(X.mean(numeric_only=True))
        if Xf.isna().any().any():
            self._is_trained = False
            return
        
        try:
            self.model = LinearRegression()
            self.model.fit(Xf, y)
            # Calculate R² for confidence
            self._training_r2 = float(self.model.score(Xf, y))
            self._is_trained = True
        except Exception:
            self._is_trained = False

    def _compute_stability_score(
        self, features: Dict[str, float], history: Optional[pd.Series] = None
    ) -> float:
        """
        Compute stability score based on feature consistency and streak volatility.
        
        Returns 0-1 score where 1.0 = very stable, 0.0 = highly volatile.
        """
        stability = 1.0
        
        # Check minutes volatility
        if "minutes" in features:
            minutes = features["minutes"]
            if minutes < 20 or minutes > 40:
                stability *= 0.8  # Penalize extreme minutes
        
        # Check usage rate consistency
        if "usage_rate" in features:
            usage = features["usage_rate"]
            if usage < 0.8 or usage > 1.3:
                stability *= 0.7  # Penalize extreme usage shifts
        
        # Check for streak volatility in history
        if history is not None and len(history) >= 5:
            recent = history.tail(5)
            if len(recent) > 1:
                cv = recent.std() / (recent.mean() + 1e-6)  # Coefficient of variation
                if cv > 0.4:  # High volatility
                    stability *= 0.6
                elif cv > 0.25:
                    stability *= 0.8
        
        return float(max(0.0, min(1.0, stability)))

    def _check_correlation(
        self, features: Dict[str, float]
    ) -> Tuple[bool, float]:
        """
        Check correlation between minutes, usage, and recent output.
        
        Returns: (is_valid, correlation_score)
        """
        minutes = features.get("minutes", 32.0)
        usage = features.get("usage_rate", 1.0)
        rolling_avg = features.get("rolling_avg", 0.0)
        
        # Basic sanity checks
        if minutes < 10 or minutes > 48:
            return False, 0.0
        
        if usage < 0.5 or usage > 2.0:
            return False, 0.0
        
        # Check if minutes and usage are correlated (should be)
        # Higher minutes should generally mean higher output
        expected_output = rolling_avg * (minutes / 32.0) * usage
        actual_estimate = features.get("weighted_form", rolling_avg)
        
        # If estimates are wildly different, low confidence
        if actual_estimate > 0:
            ratio = expected_output / actual_estimate
            if ratio < 0.5 or ratio > 2.0:
                return False, 0.3
        
        return True, 1.0

    def _compute_confidence(
        self, features: Dict[str, float], history: Optional[pd.Series] = None
    ) -> float:
        """
        Compute overall model confidence.
        
        Factors:
        - Model training quality (R²)
        - Feature stability
        - Correlation checks
        - Data quality
        """
        if not self._is_trained or self.model is None:
            return 0.3  # Low confidence for heuristic mode
        
        confidence = 0.5  # Base confidence
        
        # R² factor (good models have R² > 0.5)
        if self._training_r2 is not None:
            r2_factor = max(0.0, min(1.0, self._training_r2))
            confidence = 0.3 + 0.4 * r2_factor
        
        # Stability factor
        stability = self._compute_stability_score(features, history)
        confidence *= (0.7 + 0.3 * stability)
        
        # Correlation check
        is_valid, corr_score = self._check_correlation(features)
        if not is_valid:
            confidence *= 0.5  # Penalize invalid correlations
        
        confidence *= corr_score
        
        return float(max(0.0, min(1.0, confidence)))

    def predict(
        self,
        features: Dict[str, float],
        history: Optional[pd.Series] = None,
        min_confidence: float = 0.5,
    ) -> ProjectionResult:
        """
        Predict with confidence scoring and automatic fallback to heuristic if needed.
        
        Args:
            features: Feature dictionary
            history: Historical data series for stability checks
            min_confidence: Minimum confidence to use ML model (else use heuristic)
        
        Returns:
            ProjectionResult with mean, variance, confidence, stability, and model type
        """
        # Compute confidence
        confidence = self._compute_confidence(features, history)
        stability = self._compute_stability_score(features, history)
        
        # Decide whether to use ML model or heuristic
        use_ml = (
            self._is_trained
            and self.model is not None
            and confidence >= min_confidence
        )
        
        if use_ml:
            # Use trained model
            vec = np.array([[features.get(f, 0.0) for f in FEATURES]], dtype=float)
            try:
                pred = float(self.model.predict(vec)[0])
                model_type = "trained"
            except Exception:
                use_ml = False  # Fallback to heuristic
        
        if not use_ml:
            # Heuristic blend (more conservative)
            weights = np.array([0.3, 0.2, 0.15, 0.15, 0.05, -0.05, 0.1, -0.05, 0.05])
            vec = np.array([[features.get(f, 0.0) for f in FEATURES]], dtype=float)
            pred = float(np.dot(vec, weights.reshape(-1, 1))[0])
            model_type = "heuristic"
            confidence = max(0.3, confidence * 0.7)  # Reduce confidence for heuristic
        
        # Compute variance (higher variance for lower confidence)
        base_variance = max(abs(pred) * 0.15, 1.0)
        variance = base_variance * (2.0 - confidence)  # Scale up variance for low confidence
        
        # Ensure all values are finite
        def safe_float(value, default=0.0, min_val=-1e6, max_val=1e6):
            """Ensure float is finite and within bounds."""
            if not isinstance(value, (int, float)) or not np.isfinite(value):
                return default
            return float(max(min_val, min(max_val, float(value))))
        
        return ProjectionResult(
            mean=safe_float(pred, default=0.0),
            variance=safe_float(variance, default=1.0, min_val=0.0),
            confidence=safe_float(confidence, default=0.5, min_val=0.0, max_val=1.0),
            stability_score=safe_float(stability, default=0.5, min_val=0.0, max_val=1.0),
            model_type=model_type,
        )
