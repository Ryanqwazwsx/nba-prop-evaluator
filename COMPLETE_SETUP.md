# Complete Setup Guide - NBA Prop Evaluator

## 🎯 Tech Stack Implementation Status

### ✅ Completed
- **Python** → Core model + AI + projections + EV logic ✅
- **FastAPI** → API layer ✅ (Enhanced with Swagger docs)
- **PostgreSQL** → Database layer ✅ (Hybrid caching with graceful fallback)
- **Next.js/React** → Frontend foundation ✅ (Project structure created)

### 🔄 In Progress
- Database migrations (Alembic configured, needs initial migration)
- Frontend component migration (structure ready, needs components)

### 📋 Remaining
- Frontend component implementation
- Hosting configuration (AWS/Render/Railway)
- Production deployment

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Backend dependencies
pip install -r requirements.txt

# Frontend dependencies (when ready)
cd frontend
npm install
```

### 2. Database Setup

#### Option A: Local PostgreSQL
```bash
# Create database
createdb nba_prop_evaluator

# Or use the setup script
./setup_database.sh
```

#### Option B: Docker
```bash
docker run -d \
  --name postgres-nba \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=nba_prop_evaluator \
  -p 5432:5432 \
  postgres:15
```

#### Option C: Cloud (Render/Railway/AWS RDS)
- Create PostgreSQL database
- Copy connection string to `.env` file

### 3. Configure Environment

```bash
# Copy example env file
cp .env.example .env

# Edit .env and set DATABASE_URL
# For local: postgresql://postgres:postgres@localhost:5432/nba_prop_evaluator
# For cloud: [your connection string]
```

### 4. Run Database Migrations

```bash
# Create initial migration
alembic revision --autogenerate -m "Initial schema"

# Apply migrations
alembic upgrade head
```

### 5. Start Backend Server

```bash
# Development
./start_server.sh

# Or directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Start Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

---

## 📁 Project Structure

```
nba-prop-evaluator/
├── app/                          # Backend (Python/FastAPI)
│   ├── data_ingestion/          # Data fetching (PrizePicks, NBA API)
│   ├── database/                 # Database layer (NEW)
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── connection.py        # DB connection & sessions
│   │   ├── repositories.py      # Data access layer
│   │   └── cache_adapter.py    # Hybrid cache (DB + memory)
│   ├── logic/                   # Business logic (EV, injuries, etc.)
│   ├── models/                  # ML/Analytics models
│   └── main.py                  # FastAPI app
├── frontend/                     # Frontend (Next.js/React) (NEW)
│   ├── package.json
│   ├── next.config.js
│   └── [components to be created]
├── ui/                          # Legacy UI (vanilla JS)
├── alembic/                     # Database migrations (NEW)
│   ├── env.py
│   └── versions/
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template (NEW)
└── setup_database.sh            # Database setup script (NEW)
```

---

## 🔧 Configuration

### Environment Variables

Create `.env` file:

```bash
# Database
DATABASE_URL=postgresql://user:password@host:5432/dbname

# API
API_HOST=0.0.0.0
API_PORT=8000

# Environment
ENVIRONMENT=development
```

### Database Connection

The app uses a **hybrid caching strategy**:
- **With Database**: Uses PostgreSQL for persistent caching
- **Without Database**: Falls back to in-memory caching (no breaking changes)

Check logs for:
- `[APP] Database initialized successfully` ✅ Database connected
- `[APP] Warning: Could not initialize database` ⚠️ Using in-memory cache only

---

## 📊 API Endpoints

### Main Endpoints

- `GET /api/props` - Stream props with Server-Sent Events
- `POST /api/parlay` - Analyze parlay combinations
- `GET /api/health` - Health check

### Documentation

- `GET /api/docs` - Swagger UI (interactive API docs)
- `GET /api/redoc` - ReDoc (alternative API docs)

---

## 🗄️ Database Schema

### Tables

1. **`player_game_logs`** - NBA player game statistics
   - Caches game logs from NBA API
   - Reduces API calls significantly
   - Indexed by player_id, season, game_date

2. **`props`** - PrizePicks props
   - Stores prop data from PrizePicks API
   - Indexed by player_id, stat_type, line

3. **`computed_probabilities`** - Cached calculations
   - Stores probability calculations and EV
   - TTL-based expiration
   - Indexed by prop_key

---

## 🎨 Frontend Migration

### Current Status
- ✅ Next.js project structure created
- ✅ TypeScript configuration
- ✅ API proxy configuration
- ⏳ Component migration in progress

### Migration Plan
1. Create React components from vanilla JS
2. Set up Zustand state management
3. Implement Server-Sent Events client
4. Add responsive design improvements
5. Deploy to production

---

## 🚢 Deployment

### Backend (FastAPI)

#### Render
```yaml
# render.yaml
services:
  - type: web
    name: nba-prop-evaluator-api
    env: python
    buildCommand: pip install -r requirements.txt
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
    envVars:
      - key: DATABASE_URL
        sync: false
```

#### Railway
- Connect GitHub repo
- Add PostgreSQL service
- Set DATABASE_URL environment variable
- Deploy

#### AWS (EC2/ECS)
- Set up RDS PostgreSQL
- Deploy FastAPI to EC2/ECS
- Configure environment variables
- Set up load balancer

### Frontend (Next.js)

#### Vercel (Recommended)
```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
cd frontend
vercel
```

#### Other Platforms
- Netlify
- Railway
- AWS Amplify

---

## 🔍 Monitoring & Debugging

### Check Database Connection
```bash
# Test connection
psql $DATABASE_URL -c "SELECT 1"

# Check tables
psql $DATABASE_URL -c "\dt"
```

### View Logs
```bash
# Backend logs
tail -f server.log

# Database logs (if using Docker)
docker logs postgres-nba
```

### API Health Check
```bash
curl http://localhost:8000/api/health
```

---

## 📈 Performance Optimizations

### Implemented
- ✅ Database caching (persistent across restarts)
- ✅ Hybrid cache adapter (graceful fallback)
- ✅ Connection pooling (10 connections, 20 overflow)
- ✅ Request deduplication (prevents duplicate API calls)
- ✅ Concurrent processing (200 workers, 20 API semaphore)

### Benefits
- **Faster**: Database cache reduces API calls
- **Reliable**: Data persists across restarts
- **Scalable**: Database handles concurrent requests
- **Resilient**: Falls back gracefully if DB unavailable

---

## 🐛 Troubleshooting

### Database Connection Issues
```bash
# Check if PostgreSQL is running
pg_isready

# Test connection
psql -h localhost -U postgres -d nba_prop_evaluator
```

### Migration Issues
```bash
# Reset migrations (CAUTION: deletes data)
alembic downgrade base
alembic upgrade head
```

### Import Errors
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

---

## 📚 Documentation

- `MIGRATION_PLAN.md` - Full migration roadmap
- `DATABASE_INTEGRATION.md` - Database setup details
- `README.md` - Original project documentation

---

## ✅ Next Steps

1. **Complete Database Setup**
   - Run initial migration
   - Verify database connection
   - Test caching

2. **Frontend Migration**
   - Create React components
   - Implement state management
   - Migrate UI from vanilla JS

3. **Production Deployment**
   - Set up hosting
   - Configure environment variables
   - Deploy backend and frontend

4. **Monitoring**
   - Set up logging
   - Add error tracking
   - Monitor performance

---

## 🎉 Success Indicators

- ✅ Database initialized successfully
- ✅ Props processing faster (database cache working)
- ✅ Data persists across server restarts
- ✅ API documentation accessible at `/api/docs`
- ✅ Frontend connects to backend
- ✅ All 3500+ props process within 1 minute

