#!/bin/bash
# NBA Prop Evaluator - Start Server Script
# Usage: ./start-server.sh or source start-server.sh

# CRITICAL: Set OpenBLAS to single-threaded BEFORE Python starts
# This prevents crashes even when Python is idle
export OPENBLAS_NUM_THREADS=1
export GOTO_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export SCIPY_THREADING=0
export PYTHONUNBUFFERED=1
export OPENBLAS_MAIN_FREE=1
export OPENBLAS_VERBOSE=0

# macOS-specific fixes
if [[ "$OSTYPE" == "darwin"* ]]; then
    export OMP_THREAD_LIMIT=1
fi

cd /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
source .venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

