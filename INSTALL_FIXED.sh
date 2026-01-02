#!/bin/bash

# Fixed installation script that handles common issues

set -e

echo "🔧 NBA Prop Evaluator - Fixed Installation"
echo "============================================"
echo ""

# Check Python version
echo "📋 Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}' | cut -d. -f1,2)
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]); then
    echo "⚠️  Python version is $PYTHON_VERSION (requires 3.9+)"
    echo "   Trying to find Python 3.9+..."
    if command -v python3.9 &> /dev/null; then
        PYTHON_CMD=python3.9
        echo "✅ Found python3.9"
    elif command -v python3.11 &> /dev/null; then
        PYTHON_CMD=python3.11
        echo "✅ Found python3.11"
    else
        echo "❌ Please install Python 3.9 or higher"
        exit 1
    fi
else
    PYTHON_CMD=python3
    echo "✅ Python version $PYTHON_VERSION is compatible"
fi

# Install Python dependencies
echo ""
echo "📦 Installing Python dependencies..."
$PYTHON_CMD -m pip install --upgrade pip
$PYTHON_CMD -m pip install -r requirements.txt

echo ""
echo "✅ Python dependencies installed"

# Start PostgreSQL
echo ""
echo "🗄️  Starting PostgreSQL..."
if command -v docker &> /dev/null; then
    # Try newer docker compose syntax
    if docker compose version &> /dev/null 2>&1; then
        echo "Using 'docker compose' (newer syntax)..."
        docker compose up -d postgres
    elif command -v docker-compose &> /dev/null; then
        echo "Using 'docker-compose' (older syntax)..."
        docker-compose up -d postgres
    else
        echo "⚠️  Docker Compose not found. Please install Docker Desktop or docker-compose"
        echo "   PostgreSQL is optional - app will use in-memory caching"
    fi
    
    if docker ps | grep -q nba-prop-evaluator-db; then
        echo "✅ PostgreSQL container is running"
        echo "   Waiting for database to be ready..."
        sleep 5
    fi
else
    echo "⚠️  Docker not found. PostgreSQL is optional - app will use in-memory caching"
fi

# Run migrations
echo ""
echo "🔄 Running database migrations..."
if $PYTHON_CMD -m alembic upgrade head 2>/dev/null; then
    echo "✅ Database migrations completed"
else
    echo "⚠️  Migrations failed (database might not be available)"
    echo "   This is OK - app will use in-memory caching"
fi

# Frontend setup
echo ""
echo "⚛️  Setting up frontend..."
if command -v npm &> /dev/null && [ -d "frontend" ]; then
    cd frontend
    if [ ! -d "node_modules" ]; then
        npm install
        echo "✅ Frontend dependencies installed"
    else
        echo "✅ Frontend dependencies already installed"
    fi
    cd ..
else
    echo "⚠️  npm not found or frontend directory missing"
fi

echo ""
echo "============================================"
echo "✅ Installation Complete!"
echo "============================================"
echo ""
echo "Next steps:"
echo "1. Start backend: ./start_server.sh"
echo "2. Start frontend: cd frontend && npm run dev"
echo ""

