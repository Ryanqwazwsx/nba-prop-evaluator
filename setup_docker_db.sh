#!/bin/bash

# Script to set up Docker and PostgreSQL for NBA Prop Evaluator
set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "🐳 Setting up Docker and PostgreSQL..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed."
    echo ""
    echo "Please install Docker Desktop:"
    echo "  1. Visit: https://www.docker.com/products/docker-desktop"
    echo "  2. Download Docker Desktop for Mac"
    echo "  3. Install and start Docker Desktop"
    echo "  4. Run this script again: ./setup_docker_db.sh"
    echo ""
    echo "Or install via Homebrew:"
    echo "  brew install --cask docker"
    echo ""
    echo "See INSTALL_DOCKER.md for detailed instructions."
    exit 1
fi

# Check if Docker is running
if ! docker info &> /dev/null; then
    echo "❌ Docker is not running."
    echo ""
    echo "Please:"
    echo "  1. Open Docker Desktop from Applications"
    echo "  2. Wait for Docker to start (whale icon in menu bar should be steady)"
    echo "  3. Run this script again: ./setup_docker_db.sh"
    exit 1
fi

echo "✅ Docker is installed and running"

# Check for docker-compose or docker compose
DOCKER_COMPOSE_CMD=""
if command -v docker-compose &> /dev/null; then
    DOCKER_COMPOSE_CMD="docker-compose"
elif docker compose version &> /dev/null; then
    DOCKER_COMPOSE_CMD="docker compose"
else
    echo "❌ Neither 'docker-compose' nor 'docker compose' is available"
    exit 1
fi

echo "✅ Using: $DOCKER_COMPOSE_CMD"

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file..."
    cat > .env << EOF
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/nba_prop_evaluator
API_HOST=0.0.0.0
API_PORT=8000
ENVIRONMENT=development
LOG_LEVEL=INFO
EOF
    echo "✅ Created .env file"
else
    echo "✅ .env file already exists"
fi

# Start PostgreSQL container
echo "🚀 Starting PostgreSQL container..."
$DOCKER_COMPOSE_CMD up -d postgres

# Wait for PostgreSQL to be ready
echo "⏳ Waiting for PostgreSQL to be ready..."
MAX_WAIT=30
WAIT_COUNT=0
while ! docker exec nba-prop-evaluator-db pg_isready -U postgres &> /dev/null; do
    if [ $WAIT_COUNT -ge $MAX_WAIT ]; then
        echo "❌ PostgreSQL did not become ready within $MAX_WAIT seconds"
        exit 1
    fi
    sleep 1
    WAIT_COUNT=$((WAIT_COUNT + 1))
    echo -n "."
done
echo ""
echo "✅ PostgreSQL is ready"

# Run Alembic migrations
echo "📦 Running database migrations..."
if [ -d ".venv" ]; then
    source .venv/bin/activate
    echo "📦 Ensuring all dependencies are installed (including greenlet)..."
    pip install -q greenlet  # Ensure greenlet is installed for async SQLAlchemy
    if command -v alembic &> /dev/null || python -m alembic --help &> /dev/null; then
        python -m alembic upgrade head
        echo "✅ Migrations completed"
    else
        echo "⚠️  Alembic not found, skipping migrations (tables will be created on first run)"
    fi
else
    echo "⚠️  Virtual environment not found, skipping migrations"
fi

echo ""
echo "🎉 Docker and PostgreSQL setup complete!"
echo ""
echo "Database connection: postgresql://postgres:postgres@localhost:5432/nba_prop_evaluator"
echo ""
echo "To start the app:"
echo "  source .venv/bin/activate"
echo "  ./start_server.sh"

