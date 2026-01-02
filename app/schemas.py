from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class Prop(BaseModel):
    playerId: str
    playerName: str
    team: Optional[str]
    opponent: Optional[str]
    statType: str
    line: float
    directionOptions: List[str]
    gameTime: Optional[datetime]
    payoutType: Optional[str]
    rawBoardSource: dict
    projections: Optional[dict] = None
    probabilities: Optional[dict] = None
    ev: Optional[dict] = None
    rationale: Optional[str] = None
    # Enhanced fields
    model_confidence: Optional[float] = None  # 0-1 confidence score
    distribution_type: Optional[str] = None  # "gaussian", "negbin", "poisson", "synthetic"
    recommendation_tier: Optional[str] = None  # "elite", "strong", "caution", "avoid"
    context_factors: Optional[dict] = None  # Applied adjustments
    data_source: Optional[str] = None  # "real_nba", "cached", "synthetic"


class ParlayLeg(BaseModel):
    propId: str
    direction: str  # "MORE" or "LESS"
    probability: float


class ParlayRequest(BaseModel):
    legs: List[ParlayLeg]
    type: str  # "power" or "flex"


class ParlayResult(BaseModel):
    hit_probability: float
    expected_value: float
    payout: float

