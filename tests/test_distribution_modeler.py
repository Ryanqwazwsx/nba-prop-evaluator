"""
Tests for Distribution Modeler
"""

import pytest
import numpy as np
from app.engine.distribution_modeler import DistributionModeler


class TestDistributionModeler:
    """Test suite for DistributionModeler."""

    def setup_method(self):
        """Set up test fixtures."""
        self.modeler = DistributionModeler()

    def test_fit_normal_distribution(self):
        """Test fitting normal distribution."""
        # Generate sample data
        data = np.random.normal(25.0, 5.0, 100)

        # Fit distribution
        result = self.modeler.fit_distribution(data, "Points", method="mle")

        # Assertions
        assert result["type"] in ["normal", "negative_binomial"]
        assert "params" in result
        assert "mu" in result["params"] or "lambda" in result["params"]

    def test_fit_poisson_distribution(self):
        """Test fitting Poisson distribution."""
        # Generate sample data
        data = np.random.poisson(3.0, 100)

        # Fit distribution
        result = self.modeler.fit_distribution(data, "Steals", method="mle")

        # Assertions
        assert result["type"] in ["poisson", "negative_binomial", "normal"]
        assert "params" in result

    def test_calculate_probability_over(self):
        """Test probability calculation for over."""
        distribution = {
            "type": "normal",
            "params": {"mu": 25.0, "sigma": 5.0}
        }

        prob = self.modeler.calculate_probability(distribution, 20.0, "over")
        assert 0.0 <= prob <= 1.0
        assert prob > 0.5  # Should be > 50% for line below mean

    def test_calculate_probability_under(self):
        """Test probability calculation for under."""
        distribution = {
            "type": "normal",
            "params": {"mu": 25.0, "sigma": 5.0}
        }

        prob = self.modeler.calculate_probability(distribution, 30.0, "under")
        assert 0.0 <= prob <= 1.0
        assert prob > 0.5  # Should be > 50% for line above mean

    def test_generate_samples(self):
        """Test sample generation."""
        distribution = {
            "type": "normal",
            "params": {"mu": 25.0, "sigma": 5.0}
        }

        samples = self.modeler.generate_samples(distribution, n_samples=1000)
        assert len(samples) == 1000
        assert np.abs(np.mean(samples) - 25.0) < 2.0  # Within 2 std
        assert np.abs(np.std(samples) - 5.0) < 1.0  # Within reasonable range

    def test_insufficient_data_fallback(self):
        """Test fallback behavior with insufficient data."""
        data = np.array([10.0, 15.0])  # Only 2 data points

        result = self.modeler.fit_distribution(data, "Points", method="mle")
        assert result["type"] == "normal"  # Should fallback to normal
        assert "params" in result

