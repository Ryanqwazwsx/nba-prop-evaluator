#!/bin/bash

# NBA Prop Evaluator Startup Script

# Navigate to project directory
cd "$(dirname "$0")"

# Activate virtual environment
if [ -d ".venv" ]; then
    source .venv/bin/activate
else
    echo "Error: Virtual environment not found. Please run: python3 -m venv .venv"
    exit 1
fi

# Start the server
echo "Starting NBA Prop Evaluator..."
echo "Server will be available at: http://127.0.0.1:8000"
echo "Press CTRL+C to stop the server"
echo ""

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

