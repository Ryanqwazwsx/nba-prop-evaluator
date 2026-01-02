"""
Monte Carlo Simulation Engine for NBA Player Props

Uses advanced simulation techniques to:
- Generate outcome distributions
- Calculate win probabilities
- Estimate confidence intervals
- Perform sensitivity analysis
"""

import numpy as np
from numba import jit
from typing import Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


@jit(nopython=True, cache=True)
def _simulate_games_numba(
    mean: float, std: float, n_simulations: int
) -> np.ndarray:
    """Numba-accelerated simulation core."""
    return np.random.normal(mean, std, n_simulations)


class MonteCarloSimulator:
    """
    Elite Monte Carlo simulation engine for NBA prop predictions.
    Optimized with Numba JIT compilation for speed.
    """

    def __init__(self, n_simulations: int = 100000):
        """
        Initialize Monte Carlo simulator.

        Args:
            n_simulations: Number of simulations to run (default: 100k)
        """
        self.n_simulations = n_simulations

    def simulate_prop(
        self,
        mean: float,
        std: float,
        line: float,
        distribution_type: str = "normal"
    ) -> Dict:
        """
        Simulate prop outcomes and calculate probabilities.

        Args:
            mean: Expected value
            std: Standard deviation
            line: Betting line
            distribution_type: Type of distribution ("normal", "poisson", etc.)

        Returns:
            Dictionary with probabilities, statistics, and distribution
        """
        if distribution_type == "normal":
            samples = np.random.normal(mean, std, self.n_simulations)
        elif distribution_type == "poisson":
            samples = np.random.poisson(mean, self.n_simulations)
        else:
            # Default to normal
            samples = np.random.normal(mean, std, self.n_simulations)

        # Calculate probabilities
        over_count = np.sum(samples > line)
        under_count = np.sum(samples < line)
        push_count = np.sum(samples == line)

        prob_over = over_count / self.n_simulations
        prob_under = under_count / self.n_simulations
        prob_push = push_count / self.n_simulations

        # Calculate statistics
        mean_sim = np.mean(samples)
        std_sim = np.std(samples)
        median_sim = np.median(samples)

        # Percentiles for confidence intervals
        percentiles = np.percentile(samples, [5, 25, 50, 75, 95])

        return {
            "prob_over": float(prob_over),
            "prob_under": float(prob_under),
            "prob_push": float(prob_push),
            "mean": float(mean_sim),
            "std": float(std_sim),
            "median": float(median_sim),
            "percentiles": {
                "p5": float(percentiles[0]),
                "p25": float(percentiles[1]),
                "p50": float(percentiles[2]),
                "p75": float(percentiles[3]),
                "p95": float(percentiles[4]),
            },
            "samples": samples,  # For further analysis
        }

    def simulate_multiple_props(
        self,
        means: np.ndarray,
        stds: np.ndarray,
        lines: np.ndarray,
        correlation_matrix: Optional[np.ndarray] = None
    ) -> Dict:
        """
        Simulate multiple correlated props (e.g., Pts+Rebs+Asts).

        Args:
            means: Array of expected values
            stds: Array of standard deviations
            lines: Array of betting lines
            correlation_matrix: Correlation matrix between props (optional)

        Returns:
            Dictionary with combined probabilities
        """
        n_props = len(means)

        if correlation_matrix is None:
            # Independent simulation
            samples = np.random.normal(means, stds, (self.n_simulations, n_props))
        else:
            # Multivariate normal with correlation
            cov_matrix = np.outer(stds, stds) * correlation_matrix
            samples = np.random.multivariate_normal(means, cov_matrix, self.n_simulations)

        # Calculate combined stats (e.g., PRA = Pts + Rebs + Asts)
        combined = np.sum(samples, axis=1)
        combined_line = np.sum(lines)

        over_count = np.sum(combined > combined_line)
        prob_over = over_count / self.n_simulations

        return {
            "prob_over": float(prob_over),
            "prob_under": float(1.0 - prob_over),
            "mean": float(np.mean(combined)),
            "std": float(np.std(combined)),
            "samples": combined,
        }

    def calculate_ev(
        self,
        prob_win: float,
        odds: float = -110,  # American odds format
    ) -> Dict:
        """
        Calculate Expected Value (EV) from win probability and odds.

        Args:
            prob_win: Probability of winning the bet
            odds: American odds (e.g., -110)

        Returns:
            Dictionary with EV and ROI
        """
        # Convert American odds to decimal
        if odds > 0:
            decimal_odds = (odds / 100) + 1
        else:
            decimal_odds = (100 / abs(odds)) + 1

        # Calculate EV
        ev = (prob_win * (decimal_odds - 1)) - ((1 - prob_win) * 1)
        roi = ev * 100  # ROI as percentage

        return {
            "ev": float(ev),
            "roi": float(roi),
            "prob_win": float(prob_win),
            "decimal_odds": float(decimal_odds),
        }

    def sensitivity_analysis(
        self,
        mean: float,
        std: float,
        line: float,
        mean_range: Tuple[float, float] = (-2.0, 2.0),
        std_range: Tuple[float, float] = (-1.0, 1.0)
    ) -> Dict:
        """
        Perform sensitivity analysis on mean and std.

        Args:
            mean: Base mean value
            std: Base std value
            line: Betting line
            mean_range: Range to vary mean (relative)
            std_range: Range to vary std (relative)

        Returns:
            Dictionary with sensitivity results
        """
        mean_variations = np.linspace(mean + mean_range[0], mean + mean_range[1], 11)
        std_variations = np.linspace(max(0.1, std + std_range[0]), std + std_range[1], 11)

        results = []
        for m in mean_variations:
            for s in std_variations:
                if s > 0:
                    sim_result = self.simulate_prop(m, s, line)
                    results.append({
                        "mean": float(m),
                        "std": float(s),
                        "prob_over": sim_result["prob_over"],
                    })

        return {
            "results": results,
            "base_mean": float(mean),
            "base_std": float(std),
        }

