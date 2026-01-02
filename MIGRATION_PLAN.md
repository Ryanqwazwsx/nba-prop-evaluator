# Migration Plan: NBA Prop Evaluator Tech Stack

## Current Architecture
- ✅ **Python** → Core model + AI + projections + EV logic
- ✅ **FastAPI** → API layer
- ❌ **SQL/Postgres** → Currently using in-memory caching
- ❌ **Next.js/React** → Currently vanilla JS/HTML
- ❌ **AWS/Render/Railway** → Not configured

## Target Architecture
- ✅ **Python** → Core model + AI + projections + EV logic (keep)
- ✅ **FastAPI** → API layer (keep, enhance)
- ✅ **PostgreSQL** → Store data (add)
- ✅ **Next.js/React** → Frontend dashboard (migrate)
- ✅ **AWS/Render/Railway** → Hosting (configure)

## Migration Steps

### Phase 1: Database Layer (Priority 1 - Performance & Persistence)
1. Add PostgreSQL database
2. Create schema for:
   - Player game logs (cache NBA API data)
   - Props (store PrizePicks props)
   - Computed probabilities (cache calculations)
   - User preferences/settings
3. Migrate in-memory caches to database
4. Add database connection pooling
5. Update data ingestion to use database

### Phase 2: API Enhancements
1. Add database models (SQLAlchemy)
2. Add database connection management
3. Update endpoints to use database
4. Add database migrations (Alembic)
5. Add API documentation (Swagger/OpenAPI)

### Phase 3: Frontend Migration
1. Set up Next.js project
2. Migrate UI components to React
3. Add state management (Zustand/Redux)
4. Implement real-time updates (SSE/WebSocket)
5. Add responsive design improvements

### Phase 4: Hosting & Deployment
1. Set up PostgreSQL database (AWS RDS/Render/Railway)
2. Configure environment variables
3. Set up CI/CD pipeline
4. Deploy backend (FastAPI)
5. Deploy frontend (Next.js)
6. Configure domain & SSL

## Benefits
- **Performance**: Database caching reduces API calls
- **Persistence**: Data survives server restarts
- **Scalability**: Database handles concurrent requests better
- **Modern UI**: React provides better UX
- **Production Ready**: Proper hosting and deployment

