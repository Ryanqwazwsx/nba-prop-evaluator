# 🚀 Quick Start - Execute These Commands

## One-Command Setup (Recommended)

```bash
# Run the complete setup script
./setup_all.sh
```

This will:
- ✅ Check prerequisites
- ✅ Create .env file
- ✅ Install Python dependencies
- ✅ Start PostgreSQL (Docker)
- ✅ Run database migrations
- ✅ Install frontend dependencies

## Manual Setup (Step by Step)

### 1. Start PostgreSQL

**Option A: Docker (Easiest)**
```bash
# Try newer Docker Compose syntax (recommended)
docker compose up -d

# Or use older syntax if needed
docker-compose up -d
```

**Option B: Local PostgreSQL**
```bash
createdb nba_prop_evaluator
# Or use: ./setup_database.sh
```

### 2. Configure Environment

```bash
# .env file is already created with defaults
# Edit if needed:
# DATABASE_URL=postgresql://postgres:postgres@localhost:5432/nba_prop_evaluator
```

### 3. Install Dependencies

```bash
# Backend (updated with compatible versions)
pip install -r requirements.txt

# If you get Python version errors, check your Python version:
python3 --version  # Should be 3.9+
```

# Frontend
cd frontend
npm install
cd ..
```

### 4. Run Migrations

```bash
alembic upgrade head
```

### 5. Start Services

**Terminal 1 - Backend:**
```bash
./start_server.sh
# OR
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

### 6. Verify

- Backend: http://localhost:8000/api/health
- API Docs: http://localhost:8000/api/docs
- Frontend: http://localhost:3000

## Verify Setup

```bash
python3 verify_setup.py
```

## Troubleshooting

### Database Connection Issues
```bash
# Check Docker container
docker ps | grep postgres

# Check connection
python3 -c "from app.database.connection import engine; print('OK')"
```

### Frontend Not Starting
```bash
cd frontend
rm -rf .next node_modules
npm install
npm run dev
```

### Backend Errors
```bash
# Check logs
tail -f server.log

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

## What's Next?

Once everything is running:
1. ✅ Backend on port 8000
2. ✅ Frontend on port 3000
3. ✅ Database connected (or using in-memory cache)

You're ready to use the NBA Prop Evaluator! 🎉

