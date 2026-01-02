"""
SQLAlchemy models for NBA Prop Evaluator database.
"""

from sqlalchemy import Column, String, Float, Integer, DateTime, JSON, Text, Index, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from typing import Optional

Base = declarative_base()


class PlayerGameLog(Base):
    """
    Store NBA player game log data from NBA API.
    Caches game logs to reduce API calls.
    """
    __tablename__ = "player_game_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(String, index=True, nullable=False)
    player_name = Column(String, index=True, nullable=False)
    season = Column(String, nullable=False, default="2025-26")
    game_date = Column(DateTime, nullable=False, index=True)
    
    # Game stats
    pts = Column(Float, default=0.0)
    reb = Column(Float, default=0.0)
    ast = Column(Float, default=0.0)
    fg3m = Column(Float, default=0.0)
    stl = Column(Float, default=0.0)
    blk = Column(Float, default=0.0)
    tov = Column(Float, default=0.0)
    fga = Column(Float, default=0.0)
    fta = Column(Float, default=0.0)
    
    # Additional game data
    game_id = Column(String, index=True)
    matchup = Column(String)  # e.g., "LAL vs. GSW"
    win_loss = Column(String)  # "W" or "L"
    minutes = Column(Float)
    
    # Raw data from API (JSON)
    raw_data = Column(JSON)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_player_season_date', 'player_id', 'season', 'game_date'),
        Index('idx_player_season', 'player_id', 'season'),
    )


class Prop(Base):
    """
    Store PrizePicks props.
    """
    __tablename__ = "props"
    
    id = Column(Integer, primary_key=True, index=True)
    prop_id = Column(String, unique=True, index=True, nullable=False)  # PrizePicks prop ID
    player_id = Column(String, index=True, nullable=False)
    player_name = Column(String, index=True, nullable=False)
    stat_type = Column(String, index=True, nullable=False)
    line = Column(Float, nullable=False)
    
    # Game info
    team = Column(String)
    opponent = Column(String)
    game_time = Column(DateTime, index=True)
    
    # PrizePicks data
    direction_options = Column(JSON)  # List of available directions
    payout_type = Column(String)
    raw_board_source = Column(JSON)  # Full raw data from PrizePicks API
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_player_stat_line', 'player_id', 'stat_type', 'line'),
        Index('idx_game_time', 'game_time'),
    )


class ComputedProbability(Base):
    """
    Cache computed probabilities and EV calculations.
    Reduces redundant calculations.
    """
    __tablename__ = "computed_probabilities"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Prop identifier
    prop_key = Column(String, unique=True, index=True, nullable=False)  # f"{player_id}_{stat_type}_{line}"
    player_id = Column(String, index=True, nullable=False)
    player_name = Column(String, index=True, nullable=False)
    stat_type = Column(String, index=True, nullable=False)
    line = Column(Float, nullable=False)
    
    # Computed results
    probabilities = Column(JSON)  # Over/under probabilities
    ev = Column(JSON)  # Expected value calculations
    projections = Column(JSON)  # Model projections
    rationale = Column(Text)  # Explanation text
    
    # Model metadata
    model_confidence = Column(Float)  # 0-1 confidence score
    distribution_type = Column(String)  # "gaussian", "negbin", "poisson", etc.
    recommendation_tier = Column(String)  # "elite", "strong", "caution", "avoid"
    context_factors = Column(JSON)  # Applied adjustments
    data_source = Column(String)  # "real_nba", "cached", "synthetic"
    
    # Sample size info
    num_games = Column(Integer)  # Number of games used in calculation
    
    # Timestamps
    computed_at = Column(DateTime, default=datetime.utcnow, index=True)
    expires_at = Column(DateTime, index=True)  # When this calculation expires (TTL)
    
    # Indexes
    __table_args__ = (
        Index('idx_prop_key', 'prop_key'),
        Index('idx_expires_at', 'expires_at'),
    )

