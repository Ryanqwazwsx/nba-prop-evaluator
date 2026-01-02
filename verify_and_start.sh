#!/bin/bash

# Script to verify setup and start the server
set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "🔍 Verifying Python virtual environment..."
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Creating one..."
    python3 -m venv .venv
fi

echo "📦 Activating virtual environment..."
source .venv/bin/activate

echo "🔧 Installing/updating dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ Testing imports..."
python -c "import numpy; import pandas; import fastapi; print('✅ Core packages imported successfully')" || {
    echo "❌ Import test failed. Please check error messages above."
    exit 1
}

echo "🚀 Starting server..."
echo "   Server will be available at: http://0.0.0.0:8000"
echo "   API docs will be at: http://0.0.0.0:8000/api/docs"
echo ""
echo "   Press CTRL+C to stop the server"
echo ""

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

