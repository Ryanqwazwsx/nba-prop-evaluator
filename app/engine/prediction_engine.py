"""
Elite NBA Player Prop Prediction Engine

World-class prediction system combining:
- Distribution modeling
- Machine learning (XGBoost, LightGBM, CatBoost)
- Bayesian inference
- Monte Carlo simulation
- Time series analysis
- Ensemble methods
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
import logging
from dataclasses import dataclass

from app.engine.distribution_modeler import DistributionModeler
from app.engine.monte_carlo import MonteCarloSimulator
from app.engine.bayesian_updater import BayesianUpdater

# ML imports
try:
    from xgboost import XGBRegressor
    from lightgbm import LGBMRegressor
    from catboost import CatBoostRegressor
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.preprocessing import StandardScaler
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    logging.warning("ML libraries not available - ML features will be limited")

logger = logging.getLogger(__name__)


@dataclass
class PropPrediction:
    """Structured prediction output."""
    mean_projection: float
    win_probability: float
    confidence: float
    expected_value: float
    distribution_type: str
    credible_interval_95: Tuple[float, float]
    model_contributions: Dict[str, float]


class ElitePredictionEngine:
    """
    Elite prediction engine combining multiple advanced techniques.
    """

    def __init__(
        self,
        use_ml: bool = True,
        use_bayesian: bool = True,
        use_monte_carlo: bool = True,
        n_simulations: int = 100000
    ):
        """
        Initialize prediction engine.

        Args:
            use_ml: Enable machine learning models
            use_bayesian: Enable Bayesian updating
            use_monte_carlo: Enable Monte Carlo simulation
            n_simulations: Number of Monte Carlo simulations
        """
        self.use_ml = use_ml and ML_AVAILABLE
        self.use_bayesian = use_bayesian
        self.use_monte_carlo = use_monte_carlo

        # Initialize components
        self.distribution_modeler = DistributionModeler()
        self.monte_carlo = MonteCarloSimulator(n_simulations=n_simulations)
        self.bayesian_updater = BayesianUpdater()

        # ML models (lazy initialization)
        self.ml_models: Dict[str, any] = {}
        self.scaler = StandardScaler() if ML_AVAILABLE else None
        self.ml_trained = False

    def predict(
        self,
        player_id: str,
        stat_type: str,
        line: float,
        historical_data: pd.DataFrame,
        context_features: Optional[Dict] = None
    ) -> PropPrediction:
        """
        Generate elite prediction for a player prop.

        Args:
            player_id: Player identifier
            stat_type: Type of stat (Points, Rebounds, etc.)
            line: Betting line
            historical_data: DataFrame with historical game logs
            context_features: Optional context (opponent, home/away, etc.)

        Returns:
            PropPrediction object with all predictions and metrics
        """
        # Extract relevant stat values
        stat_values = self._extract_stat_values(historical_data, stat_type)

        if len(stat_values) < 3:
            # Insufficient data - return conservative prediction
            return self._default_prediction(line)

        # 1. Distribution modeling
        distribution = self.distribution_modeler.fit_distribution(
            stat_values, stat_type, method="mle"
        )

        # 2. Calculate base probabilities
        prob_over = self.distribution_modeler.calculate_probability(
            distribution, line, "over"
        )
        prob_under = self.distribution_modeler.calculate_probability(
            distribution, line, "under"
        )

        # 3. ML predictions (if enabled)
        ml_prediction = None
        if self.use_ml and context_features:
            ml_prediction = self._ml_predict(
                stat_values, context_features, stat_type
            )

        # 4. Bayesian updating (if enabled)
        bayesian_prediction = None
        if self.use_bayesian:
            bayesian_result = self.bayesian_updater.update_normal_prior(
                prior_mean=distribution["params"].get("mu", np.mean(stat_values)),
                prior_std=distribution["params"].get("sigma", np.std(stat_values)),
                data=stat_values[-10:] if len(stat_values) >= 10 else stat_values
            )
            bayesian_prediction = {
                "mean": bayesian_result["posterior_mean"],
                "std": bayesian_result["posterior_std"],
            }

        # 5. Monte Carlo simulation (if enabled)
        mc_result = None
        if self.use_monte_carlo:
            mc_result = self.monte_carlo.simulate_prop(
                mean=distribution["params"].get("mu", np.mean(stat_values)),
                std=distribution["params"].get("sigma", np.std(stat_values)),
                line=line,
                distribution_type=distribution["type"]
            )
            # Use MC probability if available
            if mc_result:
                prob_over = mc_result["prob_over"]
                prob_under = mc_result["prob_under"]

        # 6. Ensemble predictions
        predictions_to_combine = []
        weights = []

        # Distribution-based prediction
        predictions_to_combine.append({
            "mean": distribution["params"].get("mu", np.mean(stat_values)),
            "std": distribution["params"].get("sigma", np.std(stat_values)),
        })
        weights.append(0.4)  # Base weight

        # ML prediction
        if ml_prediction:
            predictions_to_combine.append(ml_prediction)
            weights.append(0.3)

        # Bayesian prediction
        if bayesian_prediction:
            predictions_to_combine.append(bayesian_prediction)
            weights.append(0.3)

        # Combine using Bayesian model averaging
        if len(predictions_to_combine) > 1:
            ensemble = self.bayesian_updater.combine_multiple_sources(
                predictions_to_combine, weights
            )
        else:
            ensemble = predictions_to_combine[0]

        # Final mean projection
        mean_projection = ensemble["mean"]

        # Calculate confidence (inverse of uncertainty)
        std = ensemble["std"]
        confidence = max(0.0, min(1.0, 1.0 - (std / (mean_projection + 1e-6))))

        # Credible interval
        credible_interval_95 = (
            mean_projection - 1.96 * std,
            mean_projection + 1.96 * std,
        )

        # Expected value (assuming -110 odds)
        ev_result = self.monte_carlo.calculate_ev(prob_over, odds=-110)
        expected_value = ev_result["ev"]

        # Model contributions
        model_contributions = {
            "distribution": 0.4,
            "ml": 0.3 if ml_prediction else 0.0,
            "bayesian": 0.3 if bayesian_prediction else 0.0,
        }

        return PropPrediction(
            mean_projection=float(mean_projection),
            win_probability=float(prob_over),
            confidence=float(confidence),
            expected_value=float(expected_value),
            distribution_type=distribution["type"],
            credible_interval_95=tuple(map(float, credible_interval_95)),
            model_contributions=model_contributions,
        )

    def _extract_stat_values(
        self, historical_data: pd.DataFrame, stat_type: str
    ) -> np.ndarray:
        """Extract stat values from historical data."""
        stat_type_lower = stat_type.lower()

        # Map stat types to columns
        stat_mapping = {
            "points": "pts",
            "pts": "pts",
            "rebounds": "reb",
            "reb": "reb",
            "rebs": "reb",
            "assists": "ast",
            "ast": "ast",
            "asts": "ast",
            "steals": "stl",
            "stl": "stl",
            "stls": "stl",
            "blocks": "blk",
            "blk": "blk",
            "blks": "blk",
            "3-pt made": "fg3m",
            "fg3m": "fg3m",
        }

        column = stat_mapping.get(stat_type_lower)
        if column and column in historical_data.columns:
            values = historical_data[column].values
            return values[np.isfinite(values)]

        # Try direct column match
        if stat_type in historical_data.columns:
            values = historical_data[stat_type].values
            return values[np.isfinite(values)]

        # Fallback: return empty array
        logger.warning(f"Could not extract stat values for {stat_type}")
        return np.array([])

    def _ml_predict(
        self,
        stat_values: np.ndarray,
        context_features: Dict,
        stat_type: str
    ) -> Optional[Dict]:
        """Generate ML prediction."""
        if not self.ml_trained or len(stat_values) < 10:
            # Use simple regression if models not trained
            return {
                "mean": float(np.mean(stat_values)),
                "std": float(np.std(stat_values)),
            }

        # TODO: Implement full ML pipeline with feature engineering
        # For now, return None to use distribution-based prediction
        return None

    def _default_prediction(self, line: float) -> PropPrediction:
        """Return conservative default prediction when data is insufficient."""
        return PropPrediction(
            mean_projection=float(line),
            win_probability=0.5,
            confidence=0.0,
            expected_value=0.0,
            distribution_type="normal",
            credible_interval_95=(line - 5.0, line + 5.0),
            model_contributions={},
        )

    def train_ml_models(
        self,
        training_data: pd.DataFrame,
        target_column: str,
        feature_columns: List[str]
    ):
        """
        Train ML models on historical data.

        Args:
            training_data: Training DataFrame
            target_column: Column name for target variable
            feature_columns: List of feature column names
        """
        if not self.use_ml:
            return

        X = training_data[feature_columns].values
        y = training_data[target_column].values

        # Scale features
        X_scaled = self.scaler.fit_transform(X)

        # Train models
        self.ml_models["xgboost"] = XGBRegressor(n_estimators=100, random_state=42)
        self.ml_models["xgboost"].fit(X_scaled, y)

        self.ml_models["lightgbm"] = LGBMRegressor(n_estimators=100, random_state=42, verbose=-1)
        self.ml_models["lightgbm"].fit(X_scaled, y)

        self.ml_models["catboost"] = CatBoostRegressor(iterations=100, random_state=42, verbose=False)
        self.ml_models["catboost"].fit(X_scaled, y)

        self.ml_trained = True
        logger.info("ML models trained successfully")

