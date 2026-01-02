"""
Distribution Modeling for NBA Player Props

Uses advanced statistical distributions based on stat type:
- Points: Normal or Negative Binomial
- Rebounds: Poisson or Negative Binomial
- Assists: Poisson or Negative Binomial
- Steals/Blocks: Poisson
- 3-PT Made: Poisson
- Combined stats: Multivariate Normal
"""

import numpy as np
from scipy import stats
from scipy.optimize import minimize
from typing import Dict, Tuple, Optional, Literal
import logging

logger = logging.getLogger(__name__)


class DistributionModeler:
    """
    Elite distribution modeling for NBA player statistics.
    Uses maximum likelihood estimation and goodness-of-fit testing.
    """

    def __init__(self):
        self.fitted_distributions: Dict[str, Dict] = {}

    def fit_distribution(
        self,
        data: np.ndarray,
        stat_type: str,
        method: Literal["mle", "moments"] = "mle"
    ) -> Dict:
        """
        Fit optimal distribution to historical data.

        Args:
            data: Historical stat values
            stat_type: Type of stat (Points, Rebounds, etc.)
            method: Fitting method (MLE or method of moments)

        Returns:
            Dictionary with distribution type, parameters, and fit metrics
        """
        if len(data) < 5:
            # Fallback to normal with sample mean/std
            return self._fit_normal_fallback(data)

        # Remove any NaN or infinite values
        data = data[np.isfinite(data)]
        if len(data) < 5:
            return self._fit_normal_fallback(data)

        # Determine best distribution based on stat type
        if stat_type.lower() in ["points", "pts"]:
            return self._fit_points_distribution(data, method)
        elif stat_type.lower() in ["rebounds", "reb", "rebs"]:
            return self._fit_rebounds_distribution(data, method)
        elif stat_type.lower() in ["assists", "ast", "asts"]:
            return self._fit_assists_distribution(data, method)
        elif stat_type.lower() in ["steals", "stl", "stls", "blocks", "blk", "blks"]:
            return self._fit_poisson_distribution(data, method)
        elif "3-pt" in stat_type.lower() or "three" in stat_type.lower():
            return self._fit_poisson_distribution(data, method)
        else:
            # Default: try multiple distributions and pick best
            return self._fit_optimal_distribution(data, method)

    def _fit_points_distribution(
        self, data: np.ndarray, method: str
    ) -> Dict:
        """Fit distribution for points (typically Normal or Negative Binomial)."""
        # Try Normal first (most common for points)
        try:
            if method == "mle":
                mu, sigma = stats.norm.fit(data)
            else:
                mu, sigma = np.mean(data), np.std(data)

            # Goodness of fit test
            ks_stat, p_value = stats.kstest(
                (data - mu) / sigma, stats.norm.cdf
            )

            if p_value > 0.05:  # Good fit
                return {
                    "type": "normal",
                    "params": {"mu": float(mu), "sigma": float(sigma)},
                    "ks_stat": float(ks_stat),
                    "p_value": float(p_value),
                    "aic": self._calculate_aic(data, "normal", {"mu": mu, "sigma": sigma}),
                }
        except Exception as e:
            logger.warning(f"Normal fit failed: {e}")

        # Try Negative Binomial (for over-dispersed data)
        try:
            if method == "mle":
                n, p = stats.nbinom.fit(data)
            else:
                mean = np.mean(data)
                var = np.var(data)
                p = mean / var if var > 0 else 0.5
                n = mean * p / (1 - p) if p < 1 else 1

            if n > 0 and 0 < p <= 1:
                return {
                    "type": "negative_binomial",
                    "params": {"n": float(n), "p": float(p)},
                    "aic": self._calculate_aic(data, "negative_binomial", {"n": n, "p": p}),
                }
        except Exception:
            pass

        # Fallback to normal
        return self._fit_normal_fallback(data)

    def _fit_rebounds_distribution(
        self, data: np.ndarray, method: str
    ) -> Dict:
        """Fit distribution for rebounds (Poisson or Negative Binomial)."""
        # Try Poisson first
        try:
            if method == "mle":
                lambda_param = np.mean(data)
            else:
                lambda_param = np.mean(data)

            if lambda_param > 0:
                # Test for over-dispersion
                variance = np.var(data)
                if variance / lambda_param < 1.5:  # Not over-dispersed
                    return {
                        "type": "poisson",
                        "params": {"lambda": float(lambda_param)},
                        "aic": self._calculate_aic(data, "poisson", {"lambda": lambda_param}),
                    }
        except Exception:
            pass

        # Try Negative Binomial (handles over-dispersion)
        try:
            if method == "mle":
                n, p = stats.nbinom.fit(data)
            else:
                mean = np.mean(data)
                var = np.var(data)
                p = mean / var if var > 0 else 0.5
                n = mean * p / (1 - p) if p < 1 else 1

            if n > 0 and 0 < p <= 1:
                return {
                    "type": "negative_binomial",
                    "params": {"n": float(n), "p": float(p)},
                    "aic": self._calculate_aic(data, "negative_binomial", {"n": n, "p": p}),
                }
        except Exception:
            pass

        return self._fit_normal_fallback(data)

    def _fit_assists_distribution(
        self, data: np.ndarray, method: str
    ) -> Dict:
        """Fit distribution for assists (similar to rebounds)."""
        return self._fit_rebounds_distribution(data, method)

    def _fit_poisson_distribution(
        self, data: np.ndarray, method: str
    ) -> Dict:
        """Fit Poisson distribution (for discrete stats like steals, blocks, 3PT)."""
        try:
            lambda_param = np.mean(data)
            if lambda_param > 0:
                return {
                    "type": "poisson",
                    "params": {"lambda": float(lambda_param)},
                    "aic": self._calculate_aic(data, "poisson", {"lambda": lambda_param}),
                }
        except Exception:
            pass

        return self._fit_normal_fallback(data)

    def _fit_optimal_distribution(
        self, data: np.ndarray, method: str
    ) -> Dict:
        """Try multiple distributions and select best by AIC."""
        distributions = []

        # Try Normal
        try:
            if method == "mle":
                mu, sigma = stats.norm.fit(data)
            else:
                mu, sigma = np.mean(data), np.std(data)
            aic = self._calculate_aic(data, "normal", {"mu": mu, "sigma": sigma})
            distributions.append({
                "type": "normal",
                "params": {"mu": float(mu), "sigma": float(sigma)},
                "aic": aic,
            })
        except Exception:
            pass

        # Try Poisson
        try:
            lambda_param = np.mean(data)
            if lambda_param > 0:
                aic = self._calculate_aic(data, "poisson", {"lambda": lambda_param})
                distributions.append({
                    "type": "poisson",
                    "params": {"lambda": float(lambda_param)},
                    "aic": aic,
                })
        except Exception:
            pass

        # Try Negative Binomial
        try:
            if method == "mle":
                n, p = stats.nbinom.fit(data)
            else:
                mean = np.mean(data)
                var = np.var(data)
                p = mean / var if var > 0 else 0.5
                n = mean * p / (1 - p) if p < 1 else 1

            if n > 0 and 0 < p <= 1:
                aic = self._calculate_aic(data, "negative_binomial", {"n": n, "p": p})
                distributions.append({
                    "type": "negative_binomial",
                    "params": {"n": float(n), "p": float(p)},
                    "aic": aic,
                })
        except Exception:
            pass

        if distributions:
            # Return distribution with lowest AIC
            return min(distributions, key=lambda x: x["aic"])

        return self._fit_normal_fallback(data)

    def _fit_normal_fallback(self, data: np.ndarray) -> Dict:
        """Fallback to normal distribution with sample statistics."""
        mu = np.mean(data) if len(data) > 0 else 0.0
        sigma = np.std(data) if len(data) > 1 else 1.0
        if sigma == 0:
            sigma = 1.0

        return {
            "type": "normal",
            "params": {"mu": float(mu), "sigma": float(sigma)},
            "aic": float('inf'),  # Unknown AIC for fallback
        }

    def _calculate_aic(
        self, data: np.ndarray, dist_type: str, params: Dict
    ) -> float:
        """Calculate Akaike Information Criterion for model selection."""
        try:
            if dist_type == "normal":
                log_likelihood = np.sum(stats.norm.logpdf(data, params["mu"], params["sigma"]))
                k = 2  # 2 parameters
            elif dist_type == "poisson":
                log_likelihood = np.sum(stats.poisson.logpmf(data, params["lambda"]))
                k = 1  # 1 parameter
            elif dist_type == "negative_binomial":
                log_likelihood = np.sum(stats.nbinom.logpmf(data, params["n"], params["p"]))
                k = 2  # 2 parameters
            else:
                return float('inf')

            aic = 2 * k - 2 * log_likelihood
            return float(aic)
        except Exception:
            return float('inf')

    def calculate_probability(
        self, distribution: Dict, line: float, direction: Literal["over", "under"]
    ) -> float:
        """
        Calculate probability of going over/under the line.

        Args:
            distribution: Fitted distribution dictionary
            line: Betting line
            direction: "over" or "under"

        Returns:
            Probability (0.0 to 1.0)
        """
        dist_type = distribution["type"]
        params = distribution["params"]

        try:
            if dist_type == "normal":
                if direction == "over":
                    prob = 1.0 - stats.norm.cdf(line, params["mu"], params["sigma"])
                else:
                    prob = stats.norm.cdf(line, params["mu"], params["sigma"])
            elif dist_type == "poisson":
                if direction == "over":
                    prob = 1.0 - stats.poisson.cdf(int(line), params["lambda"])
                else:
                    prob = stats.poisson.cdf(int(line), params["lambda"])
            elif dist_type == "negative_binomial":
                if direction == "over":
                    prob = 1.0 - stats.nbinom.cdf(int(line), params["n"], params["p"])
                else:
                    prob = stats.nbinom.cdf(int(line), params["n"], params["p"])
            else:
                # Fallback
                prob = 0.5

            # Clamp to valid range
            return max(0.0, min(1.0, prob))
        except Exception as e:
            logger.warning(f"Probability calculation failed: {e}")
            return 0.5

    def generate_samples(
        self, distribution: Dict, n_samples: int = 10000
    ) -> np.ndarray:
        """
        Generate random samples from the distribution for Monte Carlo.

        Args:
            distribution: Fitted distribution dictionary
            n_samples: Number of samples to generate

        Returns:
            Array of samples
        """
        dist_type = distribution["type"]
        params = distribution["params"]

        try:
            if dist_type == "normal":
                return np.random.normal(params["mu"], params["sigma"], n_samples)
            elif dist_type == "poisson":
                return np.random.poisson(params["lambda"], n_samples)
            elif dist_type == "negative_binomial":
                return np.random.negative_binomial(params["n"], params["p"], n_samples)
            else:
                # Fallback to normal
                mu = params.get("mu", 0.0)
                sigma = params.get("sigma", 1.0)
                return np.random.normal(mu, sigma, n_samples)
        except Exception as e:
            logger.warning(f"Sample generation failed: {e}")
            return np.random.normal(0.0, 1.0, n_samples)

