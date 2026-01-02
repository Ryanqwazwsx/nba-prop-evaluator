"""
Configuration settings for NBA Prop Prediction Engine
"""

import os
from pathlib import Path
from typing import Dict, Any

# Base directory
BASE_DIR = Path(__file__).parent.parent

# Data directories
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "model"
TRAINING_DIR = BASE_DIR / "training"
EVALUATION_DIR = BASE_DIR / "evaluation"
PREDICTIONS_DIR = BASE_DIR / "predictions"
LOGS_DIR = BASE_DIR / "logs"

# Create directories if they don't exist
for dir_path in [DATA_DIR, MODEL_DIR, TRAINING_DIR, EVALUATION_DIR, PREDICTIONS_DIR, LOGS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Database
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/nba_prop_evaluator"
)

# Prediction Engine Settings
PREDICTION_ENGINE_CONFIG: Dict[str, Any] = {
    "use_ml": True,
    "use_bayesian": True,
    "use_monte_carlo": True,
    "n_simulations": 100000,
    "min_games_required": 3,
    "confidence_threshold": 0.6,
}

# ML Model Settings
ML_CONFIG: Dict[str, Any] = {
    "xgboost": {
        "n_estimators": 100,
        "max_depth": 6,
        "learning_rate": 0.1,
        "random_state": 42,
    },
    "lightgbm": {
        "n_estimators": 100,
        "max_depth": 6,
        "learning_rate": 0.1,
        "random_state": 42,
    },
    "catboost": {
        "iterations": 100,
        "depth": 6,
        "learning_rate": 0.1,
        "random_state": 42,
    },
}

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = LOGS_DIR / "app.log"

# API Settings
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# Performance
NUMBA_CACHE = True
PARALLEL_JOBS = -1  # Use all available cores

