"""
Database connection and session management.
"""

import os
import json
import time
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

# #region agent log
try:
    with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
        f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"B","location":"connection.py:12","message":"DATABASE_URL env check","data":{"has_env":os.getenv("DATABASE_URL") is not None,"env_value_set":bool(os.getenv("DATABASE_URL"))},"timestamp":int(time.time()*1000)})+"\n")
except: pass
# #endregion

# Database URL from environment variable, with fallback for local development
# Use psycopg (v3) driver for Python 3.13 compatibility
_raw_db_url = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/nba_prop_evaluator"
)
# Convert postgresql:// to postgresql+psycopg:// if using psycopg v3
# SQLAlchemy will auto-detect, but explicit is better
if _raw_db_url.startswith("postgresql://") and not _raw_db_url.startswith("postgresql+psycopg"):
    # Try psycopg first (v3), fallback to psycopg2 if needed
    try:
        import psycopg
        DATABASE_URL = _raw_db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    except ImportError:
        # Fallback to psycopg2 if psycopg not available
        DATABASE_URL = _raw_db_url
else:
    DATABASE_URL = _raw_db_url

# #region agent log
try:
    with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
        f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"B","location":"connection.py:20","message":"DATABASE_URL value","data":{"database_url":DATABASE_URL.replace("postgres:postgres@","***:***@") if "postgres:" in DATABASE_URL else DATABASE_URL},"timestamp":int(time.time()*1000)})+"\n")
except: pass
# #endregion

# For async operations - use psycopg v3 driver (supports async)
# psycopg v3 supports async operations, so we use the same driver
# Check if psycopg is available, otherwise fall back to sync-only mode
try:
    import psycopg
    if DATABASE_URL.startswith("postgresql+psycopg://"):
        ASYNC_DATABASE_URL = DATABASE_URL  # psycopg v3 supports async
    elif DATABASE_URL.startswith("postgresql://"):
        ASYNC_DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
    else:
        ASYNC_DATABASE_URL = DATABASE_URL
except ImportError:
    # psycopg not available - use sync engine only (for migrations, etc.)
    ASYNC_DATABASE_URL = None

# Create engines
# #region agent log
try:
    with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
        f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"C","location":"connection.py:28","message":"Before engine creation","data":{},"timestamp":int(time.time()*1000)})+"\n")
except: pass
# #endregion
try:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=20)
    # #region agent log
    try:
        with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"C","location":"connection.py:32","message":"Engine created successfully","data":{},"timestamp":int(time.time()*1000)})+"\n")
    except: pass
    # #endregion
except Exception as e:
    # #region agent log
    try:
        with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"C","location":"connection.py:36","message":"Engine creation failed","data":{"error":str(e),"error_type":type(e).__name__},"timestamp":int(time.time()*1000)})+"\n")
    except: pass
    # #endregion
    raise

# Create async engine only if psycopg is available and ASYNC_DATABASE_URL is set
if ASYNC_DATABASE_URL:
    try:
        async_engine = create_async_engine(ASYNC_DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=20)
        # #region agent log
        try:
            with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"C","location":"connection.py:60","message":"Async engine created successfully","data":{},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
    except ImportError as e:
        # #region agent log
        try:
            with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"C","location":"connection.py:66","message":"Async engine creation failed - missing dependency","data":{"error":str(e),"error_type":type(e).__name__,"suggestion":"Install greenlet: pip install greenlet"},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
        async_engine = None  # Fall back to sync-only mode
    except Exception as e:
        # #region agent log
        try:
            with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"C","location":"connection.py:72","message":"Async engine creation failed","data":{"error":str(e),"error_type":type(e).__name__},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
        async_engine = None  # Fall back to sync-only mode
else:
    async_engine = None  # psycopg not available, async operations disabled

# Session factories
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
# Only create async session factory if async engine is available
if async_engine:
    AsyncSessionLocal = async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
else:
    AsyncSessionLocal = None


def get_db() -> Generator[Session, None, None]:
    """
    Dependency for FastAPI to get database session.
    Use in route handlers: db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_async_db() -> AsyncSession:
    """
    Async database session dependency.
    Use in async route handlers: db: AsyncSession = Depends(get_async_db)
    """
    async with AsyncSessionLocal() as session:
        yield session


def init_db():
    """
    Initialize database tables.
    Call this on application startup.
    """
    import json
    import time
    # #region agent log
    try:
        with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"D","location":"connection.py:58","message":"init_db() entry","data":{},"timestamp":int(time.time()*1000)})+"\n")
    except: pass
    # #endregion
    
    from app.database.models import Base
    try:
        # #region agent log
        try:
            with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"D","location":"connection.py:65","message":"Before create_all","data":{},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
        
        # Test connection first
        with engine.connect() as conn:
            # #region agent log
            try:
                with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                    f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"D","location":"connection.py:70","message":"Connection test started","data":{},"timestamp":int(time.time()*1000)})+"\n")
            except: pass
            # #endregion
            conn.execute(text("SELECT 1"))
            # #region agent log
            try:
                with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                    f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"D","location":"connection.py:73","message":"Connection test successful","data":{},"timestamp":int(time.time()*1000)})+"\n")
            except: pass
            # #endregion
        
        Base.metadata.create_all(bind=engine)
        # #region agent log
        try:
            with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"D","location":"connection.py:78","message":"create_all completed","data":{},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
        print("[DB] Database tables initialized")
    except Exception as e:
        # #region agent log
        try:
            with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"D","location":"connection.py:82","message":"init_db() error","data":{"error":str(e),"error_type":type(e).__name__},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
        raise

