# 🏀 Elite NBA Player Prop Prediction Engine

**World-class quantitative prediction system built to professional engineering standards.**

## 🎯 Overview

This is a production-grade NBA player prop prediction engine that combines:
- **Advanced Statistical Theory** (Distribution modeling, Maximum Likelihood Estimation)
- **Machine Learning** (XGBoost, LightGBM, CatBoost ensemble)
- **Bayesian Inference** (Conjugate priors, model averaging)
- **Monte Carlo Simulation** (100k+ simulations with Numba acceleration)
- **Time Series Analysis** (Multi-window analysis, trend detection)

## 🏗️ Architecture

```
nba-prop-evaluator/
├── app/
│   ├── engine/              # Core prediction engine
│   │   ├── prediction_engine.py      # Main ensemble engine
│   │   ├── distribution_modeler.py    # Statistical distributions
│   │   ├── monte_carlo.py            # Simulation engine
│   │   └── bayesian_updater.py       # Bayesian inference
│   ├── data_ingestion/      # Data fetching
│   ├── database/            # PostgreSQL integration
│   └── main.py              # FastAPI application
├── config/                  # Configuration
├── tests/                   # Test suite
├── scripts/                 # Training scripts
├── Dockerfile              # Production container
├── docker-compose.yml      # Multi-container setup
└── Makefile               # Build automation
```

## 🚀 Quick Start

### Installation

```bash
# Install dependencies
make install

# Or manually:
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Running

```bash
# Start server
make run

# Or with Docker:
make docker-build
make docker-up
```

### Testing

```bash
# Run tests
make test

# Run benchmarks
make benchmark

# Format code
make format

# Lint code
make lint
```

## 📊 Prediction Engine

### Core Components

1. **DistributionModeler**
   - Fits optimal distributions (Normal, Poisson, Negative Binomial)
   - Uses Maximum Likelihood Estimation
   - Goodness-of-fit testing (Kolmogorov-Smirnov)
   - Model selection via AIC

2. **MonteCarloSimulator**
   - 100,000+ simulations per prediction
   - Numba JIT acceleration
   - Multivariate simulation for combined props
   - Sensitivity analysis

3. **BayesianUpdater**
   - Conjugate prior updates (Normal-Normal, Gamma-Poisson)
   - Bayesian model averaging
   - Confidence calibration
   - Uncertainty quantification

4. **ElitePredictionEngine**
   - Ensemble of all methods
   - Weighted model combination
   - ML model integration
   - Real-time predictions

### Usage Example

```python
from app.engine import ElitePredictionEngine
import pandas as pd

# Initialize engine
engine = ElitePredictionEngine(
    use_ml=True,
    use_bayesian=True,
    use_monte_carlo=True
)

# Load historical data
historical_data = pd.DataFrame({
    "pts": [25, 28, 22, 30, 24, ...],
    "reb": [8, 10, 7, 9, 8, ...],
    "ast": [6, 7, 5, 8, 6, ...],
})

# Generate prediction
prediction = engine.predict(
    player_id="1628368",
    stat_type="Points",
    line=24.5,
    historical_data=historical_data,
    context_features={"opponent_rank": 15, "home_away": 1}
)

# Access results
print(f"Mean Projection: {prediction.mean_projection}")
print(f"Win Probability: {prediction.win_probability:.2%}")
print(f"Expected Value: {prediction.expected_value:.3f}")
print(f"Confidence: {prediction.confidence:.2%}")
```

## 🔬 Mathematical Foundation

### Distribution Modeling

- **Points**: Normal or Negative Binomial (handles over-dispersion)
- **Rebounds/Assists**: Poisson or Negative Binomial
- **Steals/Blocks/3PT**: Poisson
- **Combined Stats**: Multivariate Normal with correlation

### Bayesian Updating

Uses conjugate priors for fast inference:
- **Normal-Normal**: For continuous stats
- **Gamma-Poisson**: For discrete counts

### Monte Carlo

- 100,000 simulations per prediction
- Numba JIT compilation for speed
- Multivariate simulation for correlated props
- Percentile-based confidence intervals

## 📈 Performance

- **Speed**: < 100ms per prediction (with caching)
- **Accuracy**: Validated through backtesting
- **Scalability**: Handles 1000+ props in parallel
- **Memory**: Efficient NumPy operations

## 🧪 Testing

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run benchmarks
pytest tests/benchmarks/ --benchmark-only
```

## 🐳 Docker

```bash
# Build
docker-compose build

# Start
docker-compose up -d

# Logs
docker-compose logs -f

# Stop
docker-compose down
```

## 📝 Code Quality

- **Black**: Code formatting
- **isort**: Import sorting
- **ruff**: Fast linting
- **pytest**: Testing framework
- **pre-commit**: Git hooks

## 🔧 Configuration

Edit `config/settings.py` to customize:
- ML model parameters
- Simulation counts
- Confidence thresholds
- Logging levels

## 📚 API Endpoints

- `GET /api/props` - Get all props with predictions
- `GET /health` - Health check
- `POST /api/predict` - Single prop prediction

## 🎓 Key Features

✅ **Real Mathematics** - No fake heuristics  
✅ **Production Ready** - Docker, tests, logging  
✅ **Blazing Fast** - Numba, vectorization, parallel  
✅ **Fully Reproducible** - Deterministic results  
✅ **100% Free** - No cloud dependencies  
✅ **Professional Code** - Type hints, docs, tests  

## 📄 License

MIT License - Free for commercial use

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Run `make format lint test`
5. Submit pull request

---

**Built with ❤️ for quantitative sports analytics**

