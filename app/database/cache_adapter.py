"""
Hybrid cache adapter that uses database when available, falls back to in-memory cache.
This allows the app to work with or without a database connection.
"""

from typing import Optional, Tuple, Dict
import time
from sqlalchemy.orm import Session
from app.database.repositories import PlayerGameLogRepository, ComputedProbabilityRepository
from app.database.connection import SessionLocal


class HybridCacheAdapter:
    """Adapter that uses database + in-memory cache for graceful fallback."""
    
    _db_available: Optional[bool] = None
    
    @classmethod
    def is_db_available(cls) -> bool:
        """Check if database is available (cached result)."""
        if cls._db_available is not None:
            return cls._db_available
        
        try:
            from sqlalchemy import text
            db = SessionLocal()
            db.execute(text("SELECT 1"))  # Simple query to test connection
            db.close()
            cls._db_available = True
            return True
        except Exception:
            cls._db_available = False
            return False
    
    @classmethod
    def get_player_games(
        cls,
        player_id: str,
        season: str,
        last_n: int,
        in_memory_cache: Dict,
        cache_ttl: int
    ) -> Optional[Tuple]:
        """
        Get player games from database (if available) or in-memory cache.
        Returns (DataFrame, stats_dict) or None.
        """
        # Try database first
        if cls.is_db_available():
            try:
                db = SessionLocal()
                repo = PlayerGameLogRepository(db)
                result = repo.get_recent_games(player_id, season, last_n, max_age_hours=cache_ttl // 3600)
                db.close()
                if result:
                    return result
            except Exception as e:
                import json
                # #region agent log
                try:
                    with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                        f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"DB_ERROR","location":"cache_adapter.py:58","message":"Database get_player_games error","data":{"error":str(e),"error_type":type(e).__name__,"player_id":str(player_id)[:50]},"timestamp":int(time.time()*1000)})+"\n")
                except: pass
                # #endregion
                print(f"[CACHE] Database error (falling back to memory): {e}")
        
        # Fall back to in-memory cache
        cache_key = f"{player_id}_{season}"
        if cache_key in in_memory_cache:
            cached_data = in_memory_cache[cache_key]
            # Handle both formats: old ((df, stats), timestamp) and new (df, stats, timestamp)
            if isinstance(cached_data, tuple) and len(cached_data) == 2:
                # Old format from HybridCacheAdapter.save_player_games
                (gl_df, stats), timestamp = cached_data
            elif isinstance(cached_data, tuple) and len(cached_data) == 3:
                # New format with timestamp
                gl_df, stats, timestamp = cached_data
            else:
                return None
            
            # Use smart cache invalidation if available
            try:
                from app.data_ingestion.persistent_cache import should_invalidate_cache
                if should_invalidate_cache(gl_df, timestamp, cache_ttl):
                    return None
            except:
                # Fallback to simple TTL check
                if time.time() - timestamp >= cache_ttl:
                    return None
            
                if gl_df is not None and len(gl_df) >= 1:
                    if last_n < len(gl_df):
                        return gl_df.tail(last_n), stats
                    return gl_df, stats
        
        return None
    
    @classmethod
    def save_player_games(
        cls,
        player_id: str,
        player_name: str,
        season: str,
        games_df,
        stats: Dict,
        in_memory_cache: Dict,
        cache_ttl: int
    ):
        """Save player games to database (if available) and in-memory cache."""
        # Save to database
        if cls.is_db_available():
            try:
                db = SessionLocal()
                repo = PlayerGameLogRepository(db)
                repo.save_games(player_id, player_name, season, games_df)
                db.close()
            except Exception as e:
                import json
                # #region agent log
                try:
                    with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                        f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"DB_ERROR","location":"cache_adapter.py:93","message":"Database save_player_games error","data":{"error":str(e),"error_type":type(e).__name__,"player_id":str(player_id)[:50]},"timestamp":int(time.time()*1000)})+"\n")
                except: pass
                # #endregion
                print(f"[CACHE] Database save error: {e}")
        
        # Also save to in-memory cache
        cache_key = f"{player_id}_{season}"
        gl_10 = games_df.tail(10) if len(games_df) >= 10 else games_df
        in_memory_cache[cache_key] = ((gl_10, stats), time.time())
    
    @classmethod
    def get_computed_probability(
        cls,
        prop_key: str,
        in_memory_cache: Dict,
        cache_ttl: int
    ) -> Optional[Dict]:
        """Get computed probability from database (if available) or in-memory cache."""
        # Try database first
        if cls.is_db_available():
            try:
                db = SessionLocal()
                repo = ComputedProbabilityRepository(db)
                result = repo.get_cached(prop_key, ttl_seconds=cache_ttl)
                db.close()
                if result:
                    return result
            except Exception as e:
                import json
                # #region agent log
                try:
                    with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                        f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"DB_ERROR","location":"cache_adapter.py:118","message":"Database get_computed_probability error","data":{"error":str(e),"error_type":type(e).__name__,"prop_key":str(prop_key)[:50]},"timestamp":int(time.time()*1000)})+"\n")
                except: pass
                # #endregion
                print(f"[CACHE] Database error (falling back to memory): {e}")
        
        # Fall back to in-memory cache
        if prop_key in in_memory_cache:
            cached_data, cache_timestamp = in_memory_cache[prop_key]
            if time.time() - cache_timestamp < cache_ttl:
                return cached_data
        
        return None
    
    @classmethod
    def save_computed_probability(
        cls,
        prop_key: str,
        player_id: str,
        player_name: str,
        stat_type: str,
        line: float,
        result: Dict,
        in_memory_cache: Dict,
        cache_ttl: int
    ):
        """Save computed probability to database (if available) and in-memory cache."""
        # Save to database
        if cls.is_db_available():
            try:
                db = SessionLocal()
                repo = ComputedProbabilityRepository(db)
                repo.save_cached(prop_key, player_id, player_name, stat_type, line, result, ttl_seconds=cache_ttl)
                db.close()
            except Exception as e:
                import json
                # #region agent log
                try:
                    with open('/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log', 'a') as f:
                        f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"DB_ERROR","location":"cache_adapter.py:172","message":"Database save_computed_probability error","data":{"error":str(e),"error_type":type(e).__name__,"prop_key":str(prop_key)[:50]},"timestamp":int(time.time()*1000)})+"\n")
                except: pass
                # #endregion
                print(f"[CACHE] Database save error: {e}")
        
        # Also save to in-memory cache
        in_memory_cache[prop_key] = (result, time.time())

