#!/bin/bash

# Complete setup script for NBA Prop Evaluator
# This script sets up everything: database, migrations, dependencies

set -e

echo "🏀 NBA Prop Evaluator - Complete Setup"
echo "========================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Step 1: Check prerequisites
echo "📋 Step 1: Checking prerequisites..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Python 3 found${NC}"

if ! command -v node &> /dev/null; then
    echo -e "${YELLOW}⚠️  Node.js is not installed (needed for frontend)${NC}"
else
    echo -e "${GREEN}✅ Node.js found${NC}"
fi

if ! command -v docker &> /dev/null; then
    echo -e "${YELLOW}⚠️  Docker is not installed (needed for PostgreSQL)${NC}"
    echo "   You can install PostgreSQL locally or use a cloud database"
else
    echo -e "${GREEN}✅ Docker found${NC}"
fi

# Step 2: Create .env file if it doesn't exist
echo ""
echo "📝 Step 2: Setting up environment..."
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo -e "${GREEN}✅ .env file created${NC}"
else
    echo -e "${GREEN}✅ .env file already exists${NC}"
fi

# Step 3: Install Python dependencies
echo ""
echo "📦 Step 3: Installing Python dependencies..."
if [ -d ".venv" ]; then
    echo "Virtual environment exists, activating..."
    source .venv/bin/activate || true
fi

pip install -q -r requirements.txt
echo -e "${GREEN}✅ Python dependencies installed${NC}"

# Step 4: Start PostgreSQL (Docker)
echo ""
echo "🗄️  Step 4: Setting up PostgreSQL..."
    if command -v docker &> /dev/null; then
        if docker ps | grep -q nba-prop-evaluator-db; then
            echo -e "${GREEN}✅ PostgreSQL container already running${NC}"
        else
            echo "Starting PostgreSQL with Docker..."
            # Try docker compose (newer) first, then docker-compose (older)
            if docker compose version &> /dev/null; then
                docker compose up -d postgres
            elif command -v docker-compose &> /dev/null; then
                docker-compose up -d postgres
            else
                echo -e "${YELLOW}⚠️  docker-compose not found. Trying 'docker compose'...${NC}"
                docker compose up -d postgres || {
                    echo -e "${RED}❌ Failed to start PostgreSQL container${NC}"
                    exit 1
                }
            fi
            echo "Waiting for PostgreSQL to be ready..."
            sleep 5
            echo -e "${GREEN}✅ PostgreSQL started${NC}"
        fi
else
    echo -e "${YELLOW}⚠️  Docker not available. Please set up PostgreSQL manually:${NC}"
    echo "   1. Install PostgreSQL locally, OR"
    echo "   2. Use a cloud database (AWS RDS, Render, Railway)"
    echo "   3. Update DATABASE_URL in .env file"
    echo ""
    read -p "Press Enter to continue (database will be optional)..."
fi

# Step 5: Run database migrations
echo ""
echo "🔄 Step 5: Running database migrations..."
if command -v alembic &> /dev/null || [ -f ".venv/bin/alembic" ]; then
    # Try to run migrations
    if [ -f ".venv/bin/alembic" ]; then
        .venv/bin/alembic upgrade head || {
            echo -e "${YELLOW}⚠️  Migration failed (database might not be available)${NC}"
            echo "   This is OK - the app will use in-memory caching"
        }
    else
        alembic upgrade head || {
            echo -e "${YELLOW}⚠️  Migration failed (database might not be available)${NC}"
            echo "   This is OK - the app will use in-memory caching"
        }
    fi
    echo -e "${GREEN}✅ Migrations completed${NC}"
else
    echo -e "${YELLOW}⚠️  Alembic not found. Installing...${NC}"
    pip install alembic
    alembic upgrade head || {
        echo -e "${YELLOW}⚠️  Migration failed (database might not be available)${NC}"
    }
fi

# Step 6: Install frontend dependencies
echo ""
echo "📦 Step 6: Setting up frontend..."
if command -v npm &> /dev/null && [ -d "frontend" ]; then
    cd frontend
    if [ ! -d "node_modules" ]; then
        echo "Installing frontend dependencies..."
        npm install
        echo -e "${GREEN}✅ Frontend dependencies installed${NC}"
    else
        echo -e "${GREEN}✅ Frontend dependencies already installed${NC}"
    fi
    cd ..
else
    echo -e "${YELLOW}⚠️  Frontend setup skipped (Node.js or frontend directory not found)${NC}"
fi

# Step 7: Summary
echo ""
echo "========================================"
echo -e "${GREEN}✅ Setup Complete!${NC}"
echo "========================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Start the backend server:"
echo "   ./start_server.sh"
echo "   OR"
echo "   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "2. Start the frontend (in a new terminal):"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "3. Open your browser:"
echo "   Backend API: http://localhost:8000"
echo "   API Docs: http://localhost:8000/api/docs"
echo "   Frontend: http://localhost:3000"
echo ""
echo "4. Verify database connection:"
echo "   Check backend logs for:"
echo "   '[APP] Database initialized successfully'"
echo ""

