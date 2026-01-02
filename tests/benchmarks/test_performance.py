"""
Performance benchmarks for prediction engine
"""

import pytest
import numpy as np
import pandas as pd
from app.engine.prediction_engine import ElitePredictionEngine
from app.engine.distribution_modeler import DistributionModeler
from app.engine.monte_carlo import MonteCarloSimulator


@pytest.mark.benchmark
class TestPerformance:
    """Performance benchmarks."""

    def test_distribution_fitting_speed(self, benchmark):
        """Benchmark distribution fitting speed."""
        modeler = DistributionModeler()
        data = np.random.normal(25.0, 5.0, 1000)

        result = benchmark(modeler.fit_distribution, data, "Points", "mle")
        assert result is not None

    def test_monte_carlo_simulation_speed(self, benchmark):
        """Benchmark Monte Carlo simulation speed."""
        simulator = MonteCarloSimulator(n_simulations=100000)

        result = benchmark(
            simulator.simulate_prop,
            mean=25.0,
            std=5.0,
            line=20.0,
            distribution_type="normal"
        )
        assert result is not None

    def test_prediction_engine_speed(self, benchmark):
        """Benchmark full prediction engine speed."""
        engine = ElitePredictionEngine()
        historical_data = pd.DataFrame({
            "pts": np.random.normal(25.0, 5.0, 50),
            "reb": np.random.normal(8.0, 2.0, 50),
            "ast": np.random.normal(6.0, 2.0, 50),
        })

        result = benchmark(
            engine.predict,
            player_id="test_player",
            stat_type="Points",
            line=24.5,
            historical_data=historical_data
        )
        assert result is not None

