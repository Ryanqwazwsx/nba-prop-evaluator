"""
Bayesian Updating for NBA Player Props

Uses Bayesian inference to:
- Update prior beliefs with new evidence
- Combine multiple data sources
- Quantify uncertainty
- Provide calibrated confidence intervals
"""

import numpy as np
from typing import Dict, Optional, Tuple
import logging

try:
    import pymc as pm
    import arviz as az
    PYMC_AVAILABLE = True
except ImportError:
    PYMC_AVAILABLE = False
    logging.warning("PyMC not available - Bayesian features will be limited")

logger = logging.getLogger(__name__)


class BayesianUpdater:
    """
    Bayesian updating engine for NBA prop predictions.
    Uses conjugate priors for fast inference when possible.
    Falls back to MCMC when needed.
    """

    def __init__(self):
        self.priors: Dict[str, Dict] = {}

    def update_normal_prior(
        self,
        prior_mean: float,
        prior_std: float,
        data: np.ndarray,
        data_std: Optional[float] = None
    ) -> Dict:
        """
        Update Normal-Normal conjugate prior with observed data.

        Args:
            prior_mean: Prior mean
            prior_std: Prior standard deviation
            data: Observed data points
            data_std: Known data standard deviation (if None, estimated from data)

        Returns:
            Dictionary with posterior mean, std, and confidence intervals
        """
        n = len(data)
        if n == 0:
            return {
                "posterior_mean": prior_mean,
                "posterior_std": prior_std,
                "credible_interval_95": (prior_mean - 1.96 * prior_std, prior_mean + 1.96 * prior_std),
            }

        sample_mean = np.mean(data)
        if data_std is None:
            sample_std = np.std(data, ddof=1) if n > 1 else prior_std
        else:
            sample_std = data_std

        # Conjugate prior update for Normal-Normal
        # Prior precision
        prior_precision = 1.0 / (prior_std ** 2) if prior_std > 0 else 1.0

        # Data precision
        data_precision = n / (sample_std ** 2) if sample_std > 0 else 1.0

        # Posterior precision
        posterior_precision = prior_precision + data_precision

        # Posterior mean (weighted average)
        posterior_mean = (
            (prior_precision * prior_mean + data_precision * sample_mean) / posterior_precision
        )

        # Posterior standard deviation
        posterior_std = np.sqrt(1.0 / posterior_precision) if posterior_precision > 0 else prior_std

        # 95% credible interval
        credible_interval_95 = (
            posterior_mean - 1.96 * posterior_std,
            posterior_mean + 1.96 * posterior_std,
        )

        return {
            "posterior_mean": float(posterior_mean),
            "posterior_std": float(posterior_std),
            "credible_interval_95": tuple(map(float, credible_interval_95)),
            "n_observations": n,
            "prior_weight": float(prior_precision / posterior_precision),
            "data_weight": float(data_precision / posterior_precision),
        }

    def update_poisson_prior(
        self,
        prior_alpha: float,
        prior_beta: float,
        data: np.ndarray
    ) -> Dict:
        """
        Update Gamma-Poisson conjugate prior (for discrete stats).

        Args:
            prior_alpha: Prior shape parameter (alpha)
            prior_beta: Prior rate parameter (beta)
            data: Observed count data

        Returns:
            Dictionary with posterior parameters
        """
        n = len(data)
        if n == 0:
            return {
                "posterior_alpha": prior_alpha,
                "posterior_beta": prior_beta,
                "posterior_mean": prior_alpha / prior_beta if prior_beta > 0 else 0.0,
            }

        total_count = np.sum(data)

        # Conjugate update: Gamma(alpha + sum(x), beta + n)
        posterior_alpha = prior_alpha + total_count
        posterior_beta = prior_beta + n

        posterior_mean = posterior_alpha / posterior_beta if posterior_beta > 0 else 0.0
        posterior_std = np.sqrt(posterior_alpha) / posterior_beta if posterior_beta > 0 else 0.0

        return {
            "posterior_alpha": float(posterior_alpha),
            "posterior_beta": float(posterior_beta),
            "posterior_mean": float(posterior_mean),
            "posterior_std": float(posterior_std),
            "n_observations": n,
        }

    def combine_multiple_sources(
        self,
        predictions: list,
        weights: Optional[list] = None
    ) -> Dict:
        """
        Combine predictions from multiple sources using Bayesian model averaging.

        Args:
            predictions: List of prediction dictionaries, each with 'mean' and 'std'
            weights: Optional weights for each prediction (default: equal weights)

        Returns:
            Combined prediction with weighted mean and combined uncertainty
        """
        if not predictions:
            return {"mean": 0.0, "std": 1.0}

        n = len(predictions)
        if weights is None:
            weights = [1.0 / n] * n

        # Normalize weights
        total_weight = sum(weights)
        weights = [w / total_weight for w in weights]

        # Weighted mean
        combined_mean = sum(p["mean"] * w for p, w in zip(predictions, weights))

        # Combined variance (accounting for between-model uncertainty)
        within_variance = sum(p.get("std", 1.0) ** 2 * w for p, w in zip(predictions, weights))
        between_variance = sum(
            (p["mean"] - combined_mean) ** 2 * w
            for p, w in zip(predictions, weights)
        )
        combined_variance = within_variance + between_variance
        combined_std = np.sqrt(combined_variance)

        return {
            "mean": float(combined_mean),
            "std": float(combined_std),
            "n_sources": n,
            "weights": weights,
        }

    def calculate_confidence_calibration(
        self,
        predicted_probs: np.ndarray,
        actual_outcomes: np.ndarray
    ) -> Dict:
        """
        Calculate calibration metrics for predicted probabilities.

        Args:
            predicted_probs: Array of predicted probabilities
            actual_outcomes: Array of actual binary outcomes (0 or 1)

        Returns:
            Dictionary with calibration metrics
        """
        # Brier score
        brier_score = np.mean((predicted_probs - actual_outcomes) ** 2)

        # Log loss
        epsilon = 1e-15
        clipped_probs = np.clip(predicted_probs, epsilon, 1 - epsilon)
        log_loss = -np.mean(
            actual_outcomes * np.log(clipped_probs) +
            (1 - actual_outcomes) * np.log(1 - clipped_probs)
        )

        # Calibration curve (simplified)
        n_bins = 10
        bin_edges = np.linspace(0, 1, n_bins + 1)
        bin_indices = np.digitize(predicted_probs, bin_edges) - 1
        bin_indices = np.clip(bin_indices, 0, n_bins - 1)

        calibration_data = []
        for i in range(n_bins):
            mask = bin_indices == i
            if np.sum(mask) > 0:
                mean_pred = np.mean(predicted_probs[mask])
                mean_actual = np.mean(actual_outcomes[mask])
                calibration_data.append({
                    "bin": i,
                    "mean_predicted": float(mean_pred),
                    "mean_actual": float(mean_actual),
                    "count": int(np.sum(mask)),
                })

        return {
            "brier_score": float(brier_score),
            "log_loss": float(log_loss),
            "calibration_curve": calibration_data,
        }

