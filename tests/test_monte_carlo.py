"""
Tests for Monte Carlo Simulator
"""

import pytest
import numpy as np
from app.engine.monte_carlo import MonteCarloSimulator


class TestMonteCarloSimulator:
    """Test suite for MonteCarloSimulator."""

    def setup_method(self):
        """Set up test fixtures."""
        self.simulator = MonteCarloSimulator(n_simulations=10000)

    def test_simulate_prop_normal(self):
        """Test prop simulation with normal distribution."""
        result = self.simulator.simulate_prop(
            mean=25.0,
            std=5.0,
            line=20.0,
            distribution_type="normal"
        )

        assert "prob_over" in result
        assert "prob_under" in result
        assert 0.0 <= result["prob_over"] <= 1.0
        assert 0.0 <= result["prob_under"] <= 1.0
        assert abs(result["prob_over"] + result["prob_under"] - 1.0) < 0.1
        assert result["prob_over"] > 0.5  # Line below mean

    def test_simulate_prop_poisson(self):
        """Test prop simulation with Poisson distribution."""
        result = self.simulator.simulate_prop(
            mean=3.0,
            std=1.5,
            line=2.5,
            distribution_type="poisson"
        )

        assert "prob_over" in result
        assert "prob_under" in result
        assert 0.0 <= result["prob_over"] <= 1.0

    def test_calculate_ev(self):
        """Test expected value calculation."""
        result = self.simulator.calculate_ev(
            prob_win=0.55,
            odds=-110
        )

        assert "ev" in result
        assert "roi" in result
        assert result["ev"] > 0  # Positive EV for 55% win prob at -110

    def test_simulate_multiple_props(self):
        """Test simulation of multiple correlated props."""
        means = np.array([25.0, 8.0, 6.0])  # Pts, Rebs, Asts
        stds = np.array([5.0, 2.0, 2.0])
        lines = np.array([24.5, 7.5, 5.5])

        result = self.simulator.simulate_multiple_props(means, stds, lines)

        assert "prob_over" in result
        assert "mean" in result
        assert "std" in result
        assert 0.0 <= result["prob_over"] <= 1.0

