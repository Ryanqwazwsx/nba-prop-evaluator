"""
Database repository layer for NBA Prop Evaluator.
Provides high-level data access methods.
"""

from typing import List, Optional, Tuple, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
import pandas as pd
import numpy as np
import json
from app.database.models import PlayerGameLog, Prop, ComputedProbability


def convert_numpy_types(obj: Any) -> Any:
    """
    Recursively convert NumPy types to native Python types for JSON serialization.
    """
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [convert_numpy_types(item) for item in obj]
    else:
        return obj


class PlayerGameLogRepository:
    """Repository for player game log data."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_recent_games(
        self,
        player_id: str,
        season: str = "2025-26",
        last_n: int = 10,
        max_age_hours: int = 24
    ) -> Optional[Tuple[pd.DataFrame, dict]]:
        """
        Get recent game logs for a player.
        Returns (DataFrame, stats_dict) or None if not found or stale.
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
        
        # Ensure player_id is a string (database column is VARCHAR)
        player_id_str = str(player_id)
        
        # Query recent games
        games = self.db.query(PlayerGameLog).filter(
            and_(
                PlayerGameLog.player_id == player_id_str,
                PlayerGameLog.season == season,
                PlayerGameLog.updated_at >= cutoff_time
            )
        ).order_by(desc(PlayerGameLog.game_date)).limit(last_n).all()
        
        if not games or len(games) < 1:
            return None
        
        # Convert to DataFrame
        data = []
        for game in games:
            data.append({
                "GAME_DATE": game.game_date,
                "PTS": game.pts,
                "REB": game.reb,
                "AST": game.ast,
                "FG3M": game.fg3m,
                "STL": game.stl,
                "BLK": game.blk,
                "TOV": game.tov,
                "FGA": game.fga,
                "FTA": game.fta,
                "MATCHUP": game.matchup,
                "WL": game.win_loss,
                "MIN": game.minutes,
            })
        
        df = pd.DataFrame(data)
        df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
        df = df.sort_values("GAME_DATE")
        
        # Calculate stats
        stats = {
            "pts": float(df["PTS"].mean()) if len(df) > 0 else 0.0,
            "reb": float(df["REB"].mean()) if len(df) > 0 else 0.0,
            "ast": float(df["AST"].mean()) if len(df) > 0 else 0.0,
            "fg3m": float(df["FG3M"].mean()) if len(df) > 0 else 0.0,
            "stl": float(df["STL"].mean()) if len(df) > 0 else 0.0,
            "blk": float(df["BLK"].mean()) if len(df) > 0 else 0.0,
            "tov": float(df["TOV"].mean()) if len(df) > 0 else 0.0,
            "fga": float(df["FGA"].mean()) if len(df) > 0 else 0.0,
            "fta": float(df["FTA"].mean()) if len(df) > 0 else 0.0,
        }
        
        return df, stats
    
    def save_games(self, player_id: str, player_name: str, season: str, games_df: pd.DataFrame, raw_data: Optional[dict] = None):
        """
        Save game logs to database.
        Updates existing games or creates new ones.
        """
        # Ensure player_id is a string (database column is VARCHAR)
        player_id_str = str(player_id)
        
        for _, row in games_df.iterrows():
            game_date = pd.to_datetime(row.get("GAME_DATE", row.get("GAME_DATE_EST", datetime.utcnow())))
            
            # Check if game already exists
            existing = self.db.query(PlayerGameLog).filter(
                and_(
                    PlayerGameLog.player_id == player_id_str,
                    PlayerGameLog.game_id == str(row.get("Game_ID", "")),
                    PlayerGameLog.game_date == game_date
                )
            ).first()
            
            if existing:
                # Update existing
                existing.pts = float(row.get("PTS", 0))
                existing.reb = float(row.get("REB", 0))
                existing.ast = float(row.get("AST", 0))
                existing.fg3m = float(row.get("FG3M", 0))
                existing.stl = float(row.get("STL", 0))
                existing.blk = float(row.get("BLK", 0))
                existing.tov = float(row.get("TOV", 0))
                existing.fga = float(row.get("FGA", 0))
                existing.fta = float(row.get("FTA", 0))
                existing.matchup = str(row.get("MATCHUP", ""))
                existing.win_loss = str(row.get("WL", ""))
                existing.minutes = float(row.get("MIN", 0))
                existing.updated_at = datetime.utcnow()
            else:
                # Create new
                game = PlayerGameLog(
                    player_id=player_id_str,
                    player_name=player_name,
                    season=season,
                    game_date=game_date,
                    game_id=str(row.get("Game_ID", "")),
                    pts=float(row.get("PTS", 0)),
                    reb=float(row.get("REB", 0)),
                    ast=float(row.get("AST", 0)),
                    fg3m=float(row.get("FG3M", 0)),
                    stl=float(row.get("STL", 0)),
                    blk=float(row.get("BLK", 0)),
                    tov=float(row.get("TOV", 0)),
                    fga=float(row.get("FGA", 0)),
                    fta=float(row.get("FTA", 0)),
                    matchup=str(row.get("MATCHUP", "")),
                    win_loss=str(row.get("WL", "")),
                    minutes=float(row.get("MIN", 0)),
                    raw_data=raw_data
                )
                self.db.add(game)
        
        self.db.commit()


class ComputedProbabilityRepository:
    """Repository for cached probability calculations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_cached(
        self,
        prop_key: str,
        ttl_seconds: int = 300
    ) -> Optional[dict]:
        """
        Get cached probability calculation.
        Returns None if not found or expired.
        """
        now = datetime.utcnow()
        cached = self.db.query(ComputedProbability).filter(
            and_(
                ComputedProbability.prop_key == prop_key,
                ComputedProbability.expires_at > now
            )
        ).first()
        
        if not cached:
            return None
        
        return {
            "probs": cached.probabilities,
            "ev": cached.ev,
            "projections": cached.projections,
            "rationale": cached.rationale,
            "model_confidence": cached.model_confidence,
            "distribution_type": cached.distribution_type,
            "recommendation_tier": cached.recommendation_tier,
            "context_factors": cached.context_factors,
            "data_source": cached.data_source,
        }
    
    def save_cached(
        self,
        prop_key: str,
        player_id: str,
        player_name: str,
        stat_type: str,
        line: float,
        result: dict,
        ttl_seconds: int = 300
    ):
        """
        Save probability calculation to cache.
        """
        now = datetime.utcnow()
        expires_at = now + timedelta(seconds=ttl_seconds)
        
        # Check if exists
        existing = self.db.query(ComputedProbability).filter(
            ComputedProbability.prop_key == prop_key
        ).first()
        
        # Convert NumPy types to native Python types for JSON serialization
        probs = convert_numpy_types(result.get("probs"))
        ev = convert_numpy_types(result.get("ev"))
        projections = convert_numpy_types(result.get("projections"))
        context_factors = convert_numpy_types(result.get("context_factors"))
        
        if existing:
            # Update
            existing.probabilities = probs
            existing.ev = ev
            existing.projections = projections
            existing.rationale = result.get("rationale")
            existing.model_confidence = result.get("model_confidence")
            existing.distribution_type = result.get("distribution_type")
            existing.recommendation_tier = result.get("recommendation_tier")
            existing.context_factors = context_factors
            existing.data_source = result.get("data_source")
            existing.num_games = result.get("num_games")
            existing.expires_at = expires_at
            existing.computed_at = now
        else:
            # Create new
            cached = ComputedProbability(
                prop_key=prop_key,
                player_id=player_id,
                player_name=player_name,
                stat_type=stat_type,
                line=line,
                probabilities=probs,
                ev=ev,
                projections=projections,
                rationale=result.get("rationale"),
                model_confidence=result.get("model_confidence"),
                distribution_type=result.get("distribution_type"),
                recommendation_tier=result.get("recommendation_tier"),
                context_factors=context_factors,
                data_source=result.get("data_source"),
                num_games=result.get("num_games"),
                expires_at=expires_at
            )
            self.db.add(cached)
        
        self.db.commit()

