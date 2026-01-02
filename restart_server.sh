#!/bin/bash

# NBA Prop Evaluator - Manual Restart Script

cd "$(dirname "$0")"

echo "Stopping existing server..."

# Kill any existing uvicorn processes
pkill -9 -f "uvicorn app.main:app" 2>/dev/null
pkill -9 -f "python.*main:app" 2>/dev/null

# Wait for processes to die
sleep 2

# Check if port 8000 is still in use
if lsof -i :8000 >/dev/null 2>&1; then
    echo "Warning: Port 8000 is still in use. Trying to kill processes on that port..."
    lsof -ti :8000 | xargs kill -9 2>/dev/null
    sleep 2
fi

echo "Starting server..."

# Activate virtual environment
if [ -d ".venv" ]; then
    source .venv/bin/activate
else
    echo "Error: Virtual environment not found. Please run: python3 -m venv .venv"
    exit 1
fi

# Start the server in the background
nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload > server.log 2> server.error.log &

echo ""
echo "Server started in the background!"
echo "Server will be available at: http://localhost:8000"
echo ""
echo "To view logs:"
echo "  tail -f server.log"
echo ""
echo "To stop the server:"
echo "  pkill -f 'uvicorn app.main:app'"
echo ""

