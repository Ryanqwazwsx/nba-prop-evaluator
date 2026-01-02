#!/usr/bin/env python3
"""
Training script for ML models in NBA Prop Prediction Engine
"""

import sys
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.utils.logger import setup_logger
from app.engine.prediction_engine import ElitePredictionEngine
import pandas as pd
import numpy as np

logger = setup_logger("train_models")


def main():
    """Main training function."""
    logger.info("Starting model training...")

    # Initialize engine
    engine = ElitePredictionEngine(use_ml=True)

    # TODO: Load training data from database or CSV
    # For now, generate synthetic data for demonstration
    logger.info("Generating synthetic training data...")
    n_samples = 1000
    training_data = pd.DataFrame({
        "pts": np.random.normal(25.0, 5.0, n_samples),
        "reb": np.random.normal(8.0, 2.0, n_samples),
        "ast": np.random.normal(6.0, 2.0, n_samples),
        "opponent_rank": np.random.randint(1, 31, n_samples),
        "home_away": np.random.choice([0, 1], n_samples),
        "rest_days": np.random.choice([1, 2, 3, 4], n_samples),
    })

    # Train models
    try:
        engine.train_ml_models(
            training_data=training_data,
            target_column="pts",
            feature_columns=["reb", "ast", "opponent_rank", "home_away", "rest_days"]
        )
        logger.info("✅ Model training completed successfully")
    except Exception as e:
        logger.error(f"❌ Model training failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

