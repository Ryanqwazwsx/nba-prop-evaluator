#!/bin/bash

# Setup script for NBA Prop Evaluator database

set -e

echo "🏀 NBA Prop Evaluator - Database Setup"
echo "========================================"
echo ""

# Check if PostgreSQL is installed
if ! command -v psql &> /dev/null; then
    echo "❌ PostgreSQL is not installed."
    echo "   Please install PostgreSQL first:"
    echo "   - macOS: brew install postgresql"
    echo "   - Linux: sudo apt-get install postgresql"
    echo "   - Or use Docker: docker run -d --name postgres-nba -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=nba_prop_evaluator -p 5432:5432 postgres:15"
    exit 1
fi

# Check if database exists
if psql -lqt | cut -d \| -f 1 | grep -qw nba_prop_evaluator; then
    echo "✅ Database 'nba_prop_evaluator' already exists"
else
    echo "📦 Creating database 'nba_prop_evaluator'..."
    createdb nba_prop_evaluator || {
        echo "❌ Failed to create database. Make sure PostgreSQL is running."
        exit 1
    }
    echo "✅ Database created"
fi

# Check if Alembic is installed
if ! command -v alembic &> /dev/null; then
    echo "📦 Installing Alembic..."
    pip install alembic
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from .env.example..."
    cp .env.example .env
    echo "✅ .env file created. Please update DATABASE_URL if needed."
fi

# Run migrations
echo ""
echo "🔄 Running database migrations..."
alembic upgrade head

echo ""
echo "✅ Database setup complete!"
echo ""
echo "Next steps:"
echo "1. Update .env file with your DATABASE_URL if needed"
echo "2. Start the FastAPI server: ./start_server.sh"
echo "3. Check logs for '[APP] Database initialized successfully'"

