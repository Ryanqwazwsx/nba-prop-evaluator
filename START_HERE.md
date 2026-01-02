# 🚀 Quick Start Guide

## Prerequisites
- Python 3.11+
- Node.js 18+
- Docker (optional, for PostgreSQL)

## 1. Database Setup (Choose One)

### Option A: Docker (Recommended)
```bash
# Start PostgreSQL
docker-compose up -d

# Verify it's running
docker ps
```

### Option B: Local PostgreSQL
```bash
# Create database
createdb nba_prop_evaluator

# Or use setup script
./setup_database.sh
```

### Option C: Cloud Database
- Set `DATABASE_URL` in `.env` file
- Skip to step 3

## 2. Environment Configuration

```bash
# Copy example env file
cp .env.example .env

# Edit .env and set DATABASE_URL
# For Docker: postgresql://postgres:postgres@localhost:5432/nba_prop_evaluator
# For local: [your connection string]
```

## 3. Database Migrations

```bash
# Install Python dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head
```

## 4. Start Backend

```bash
# Start FastAPI server
./start_server.sh

# Or directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at: http://localhost:8000
API docs at: http://localhost:8000/api/docs

## 5. Start Frontend

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend will be available at: http://localhost:3000

## 6. Verify Everything Works

1. **Backend Health Check**
   ```bash
   curl http://localhost:8000/api/health
   ```

2. **Database Connection**
   - Check server logs for: `[APP] Database initialized successfully`
   - If you see warnings, database is optional (uses in-memory cache)

3. **Frontend**
   - Open http://localhost:3000
   - Should see "NBA Props" header
   - Props will load via Server-Sent Events

## 🎯 What's Working

✅ **Backend (FastAPI)**
- API endpoints with Server-Sent Events
- Database caching (with fallback)
- Swagger documentation
- Health check endpoint

✅ **Frontend (Next.js/React)**
- React components
- Zustand state management
- Server-Sent Events client
- Tailwind CSS styling
- Responsive design

✅ **Database (PostgreSQL)**
- Persistent caching
- Game log storage
- Probability caching
- Automatic migrations

## 📚 Documentation

- `COMPLETE_SETUP.md` - Full setup guide
- `DATABASE_INTEGRATION.md` - Database details
- `MIGRATION_PLAN.md` - Migration roadmap

## 🐛 Troubleshooting

### Database Connection Issues
```bash
# Check if PostgreSQL is running (Docker)
docker ps

# Check connection
psql $DATABASE_URL -c "SELECT 1"
```

### Frontend Not Loading
```bash
# Clear Next.js cache
cd frontend
rm -rf .next
npm run dev
```

### Backend Errors
```bash
# Check logs
tail -f server.log

# Verify dependencies
pip install -r requirements.txt --force-reinstall
```

## 🎉 Success!

If everything is working:
- ✅ Backend running on port 8000
- ✅ Frontend running on port 3000
- ✅ Database connected (or using in-memory cache)
- ✅ Props loading in frontend
- ✅ API docs accessible

You're ready to go! 🚀

