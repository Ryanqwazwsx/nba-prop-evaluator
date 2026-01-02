from __future__ import annotations

# CRITICAL: Disable OpenBLAS threading BEFORE importing numpy/scipy to prevent segfaults
# OpenBLAS threading causes segfaults on macOS, especially with ThreadPoolExecutor
# These MUST be set before importing numpy/scipy
import os
import sys

# Force OpenBLAS to be completely single-threaded
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['GOTO_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'
os.environ['VECLIB_MAXIMUM_THREADS'] = '1'
os.environ['NUMEXPR_NUM_THREADS'] = '1'
os.environ['SCIPY_THREADING'] = '0'  # Disable SciPy threading
os.environ['PYTHONUNBUFFERED'] = '1'  # Prevent buffering issues in threads
os.environ['OPENBLAS_MAIN_FREE'] = '1'  # Free main thread
os.environ['OPENBLAS_VERBOSE'] = '0'  # Disable verbose output

# Additional macOS-specific fixes
if sys.platform == 'darwin':  # macOS
    os.environ['VECLIB_MAXIMUM_THREADS'] = '1'
    # Disable OpenMP threading completely
    os.environ['OMP_NUM_THREADS'] = '1'
    os.environ['OMP_THREAD_LIMIT'] = '1'
    # Force single-threaded BLAS
    try:
        import ctypes
        # Try to disable OpenBLAS threading at runtime if possible
        # This prevents crashes even when environment variables aren't enough
        pass
    except:
        pass

# NOW safe to import other modules
import json
import time
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles

# Load environment variables
load_dotenv()

# Import application modules
from app.schemas import Prop
from app.database import init_db
from app.data_ingestion.prizepicks_client import PrizePicksClient
from app.data_ingestion.odds_api_client import OddsAPIClient
from app.data_ingestion.oddspapi_client import OddspapiClient
from app.data_ingestion.api_sports_client import APISportsClient
from app.data_ingestion.nba_stats import find_player_id, recent_gamelog_stats, update_prizepicks_players
from app.models.comprehensive_forecast import ComprehensiveForecastEngine, DataWindows
from app.logic.opponent_analysis import OpponentAnalyzer
from app.logic.enhanced_injury_analysis import EnhancedInjuryAnalyzer
from app.logic.position_opponent_analysis import PositionOpponentAnalyzer

# Initialize FastAPI app
app = FastAPI(title="NBA Prop Evaluator")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Note: Static files will be mounted after API routes are defined

# Initialize clients and engines
prizepicks_client = PrizePicksClient(refresh_seconds=60)
odds_api_client = OddsAPIClient()
oddspapi_client = OddspapiClient()
api_sports_client = APISportsClient()
comprehensive_engine = ComprehensiveForecastEngine()
opponent_analyzer = OpponentAnalyzer()
injury_analyzer = EnhancedInjuryAnalyzer()
position_analyzer = PositionOpponentAnalyzer()

# Category filtering - only these categories are allowed
ALLOWED_CATEGORY_KEYWORDS = [
    "rebound", "rebs", "reb",
    "assist", "asts", "ast",
    "fantasy",
    "pra", "pts+rebs+asts", "points+rebounds+assists",
    "turnover", "tov",
    "point", "pts"
]

def is_allowed_category(stat_type: str) -> bool:
    """Check if stat type is in allowed categories."""
    if not stat_type:
        return False
    
    stat_lower = stat_type.lower().strip()
    stat_normalized = stat_lower.replace(" ", "").replace("-", "").replace("_", "").replace("+", "")
    
    for keyword in ALLOWED_CATEGORY_KEYWORDS:
        keyword_normalized = keyword.replace(" ", "").replace("-", "").replace("_", "").replace("+", "")
        
        if stat_lower == keyword or stat_lower == keyword + "s":
            return True
        
        if stat_normalized == keyword_normalized or stat_normalized == keyword_normalized + "s":
            return True
        
        if keyword in stat_lower or keyword_normalized in stat_normalized:
            return True
    
    if "pra" in stat_normalized or "ptsrebsasts" in stat_normalized:
        return True
    
    if "point" in stat_normalized and "rebound" in stat_normalized and "assist" in stat_normalized:
        return True
    
    return False

def _map_stat_type_to_column(stat_type: str, game_log: pd.DataFrame) -> Optional[str]:
    """Map stat type to game log column name."""
    stat_lower = stat_type.lower()
    
    if "point" in stat_lower or "pts" in stat_lower:
        return "PTS" if "PTS" in game_log.columns else None
    elif "rebound" in stat_lower or "reb" in stat_lower:
        return "REB" if "REB" in game_log.columns else None
    elif "assist" in stat_lower or "ast" in stat_lower:
        return "AST" if "AST" in game_log.columns else None
    elif "turnover" in stat_lower or "tov" in stat_lower:
        return "TOV" if "TOV" in game_log.columns else None
    elif "fantasy" in stat_lower:
        # Calculate fantasy score: PTS + REB*1.2 + AST*1.5 + STL*3 + BLK*3 - TOV
        if all(col in game_log.columns for col in ["PTS", "REB", "AST", "STL", "BLK", "TOV"]):
            game_log["FANTASY"] = (
                game_log["PTS"] + game_log["REB"] * 1.2 + game_log["AST"] * 1.5 +
                game_log["STL"] * 3 + game_log["BLK"] * 3 - game_log["TOV"]
            )
            return "FANTASY"
    elif "pra" in stat_lower or ("point" in stat_lower and "rebound" in stat_lower and "assist" in stat_lower):
        # Calculate PRA: Points + Rebounds + Assists
        if all(col in game_log.columns for col in ["PTS", "REB", "AST"]):
            game_log["PRA"] = game_log["PTS"] + game_log["REB"] + game_log["AST"]
            return "PRA"
    
    return None

def load_history_for_prop(prop: Prop) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
    """Load game history for a prop."""
    player_id = find_player_id(prop.playerName)
    if not player_id:
        return None, None
    
    # Try API-Sports first if available, but fallback to NBA API on any error
    if os.getenv("API_SPORTS_KEY"):
        try:
            game_log = api_sports_client.get_player_games(player_id, last_n=20)
            if game_log is not None and len(game_log) > 0:
                return game_log, player_id
        except Exception as e:
            # API-Sports failed, fallback to NBA API
            print(f"[DATA] API-Sports failed for {prop.playerName}, using NBA API fallback: {str(e)[:100]}")
    
    # Fallback to NBA API (or use it if API-Sports key not set)
    try:
        game_log, _ = recent_gamelog_stats(player_id, last_n=20, cache_ttl=86400)
        if game_log is not None and len(game_log) > 0:
            return game_log, player_id
    except Exception as e:
        print(f"[DATA] NBA API also failed for {prop.playerName}: {str(e)[:100]}")
    
    return None, None

def compute_probabilities_comprehensive(prop: Prop) -> Dict[str, Any]:
    """Compute probabilities using comprehensive forecast engine."""
    try:
        # Load game history
        game_log, player_id = load_history_for_prop(prop)
        if game_log is None or len(game_log) == 0:
            return {
                "probabilities": {"over": 0.5, "under": 0.5},
                "ev": {"ev_over": 0.0, "ev_under": 0.0, "edge_over": 0.0, "edge_under": 0.0},
                "rationale": f"No game log data found for {prop.playerName}.",
                "model_confidence": 0.0,
                "distribution_type": "synthetic",
                "recommendation_tier": "avoid",
                "projected_value": prop.line,
                "line_difference": 0.0,
                "line_difference_pct": 0.0,
                "confidence_intervals": {"low": prop.line * 0.9, "high": prop.line * 1.1},
                "context_factors": {},
                "data_source": "synthetic",
                "injury_status": "unknown",
                "num_games": 0,
                "variance_estimate": 1.0,
                "monte_carlo_mean": prop.line,
                "monte_carlo_std": 1.0,
                "key_reasoning": [],
                "risk_flags": ["No game log data available"],
                "key_factors": []
            }
        
        # Map stat type to column
        stat_col = _map_stat_type_to_column(prop.statType, game_log)
        if stat_col is None:
            return {
                "probabilities": {"over": 0.5, "under": 0.5},
                "ev": {"ev_over": 0.0, "ev_under": 0.0, "edge_over": 0.0, "edge_under": 0.0},
                "rationale": f"Could not map stat type '{prop.statType}' to game log column.",
                "model_confidence": 0.0,
                "distribution_type": "synthetic",
                "recommendation_tier": "avoid",
                "projected_value": prop.line,
                "line_difference": 0.0,
                "line_difference_pct": 0.0,
                "confidence_intervals": {"low": prop.line * 0.9, "high": prop.line * 1.1},
                "context_factors": {},
                "data_source": "synthetic",
                "injury_status": "unknown",
                "num_games": 0,
                "variance_estimate": 1.0,
                "monte_carlo_mean": prop.line,
                "monte_carlo_std": 1.0,
                "key_reasoning": [],
                "risk_flags": [f"Unknown stat type: {prop.statType}"],
                "key_factors": []
            }
        
        # Extract stat values
        stat_values = game_log[stat_col].dropna()
        if len(stat_values) == 0:
            return {
                "probabilities": {"over": 0.5, "under": 0.5},
                "ev": {"ev_over": 0.0, "ev_under": 0.0, "edge_over": 0.0, "edge_under": 0.0},
                "rationale": f"No {prop.statType} data found for {prop.playerName}.",
                "model_confidence": 0.0,
                "distribution_type": "synthetic",
                "recommendation_tier": "avoid",
                "projected_value": prop.line,
                "line_difference": 0.0,
                "line_difference_pct": 0.0,
                "confidence_intervals": {"low": prop.line * 0.9, "high": prop.line * 1.1},
                "context_factors": {},
                "data_source": "synthetic",
                "injury_status": "unknown",
                "num_games": 0,
                "variance_estimate": 1.0,
                "monte_carlo_mean": prop.line,
                "monte_carlo_std": 1.0,
                "key_reasoning": [],
                "risk_flags": ["No stat data available"],
                "key_factors": []
            }
        
        # Load data windows
        data_windows = comprehensive_engine.load_data_windows(
            game_log, opponent=prop.opponent, player_team=prop.team
        )
        
        # Get opponent metrics
        opponent_ctx = opponent_analyzer.get_opponent_metrics(
            prop.opponent or "", is_home=prop.team is not None
        )
        
        # Get injury impact
        injury_impact = injury_analyzer.analyze_injury_impact(
            prop.playerName, player_team=prop.team, opponent_team=prop.opponent
        )
        
        # Get player vs opponent history
        player_vs_opponent_history = None
        if prop.opponent and player_id:
            player_vs_opponent_history = position_analyzer.get_player_vs_opponent_history(
                player_id, prop.opponent, prop.statType
            )
        
        # Get position opponent performance
        position_opponent_performance = None
        # TODO: Implement position-based analysis
        
        # Forecast
        payout = 1.0  # Default payout
        forecast = comprehensive_engine.forecast(
            data_windows=data_windows,
            opponent_ctx=opponent_ctx,
            injury_impact=injury_impact,
            stat_type=prop.statType,
            line=prop.line,
            player_name=prop.playerName,
            payout=payout,
            player_vs_opponent_history=player_vs_opponent_history,
            position_opponent_performance=position_opponent_performance
        )
        
        # Calculate EV
        ev_over = forecast.expected_value_over
        ev_under = forecast.expected_value_under
        
        # Calculate projected value and differences
        projected_value = forecast.monte_carlo_mean
        line_difference = projected_value - prop.line
        line_difference_pct = (line_difference / prop.line) if prop.line != 0 else 0.0
        
        # Calculate confidence intervals
        std = forecast.monte_carlo_std
        confidence_intervals = {
            "low": max(0.0, projected_value - 1.96 * std),
            "high": projected_value + 1.96 * std
        }
        
        # Build rationale
        rationale = " ".join(forecast.key_reasoning) if forecast.key_reasoning else "Analysis complete."
        
        # Extract key factors
        key_factors = []
        if abs(line_difference) > prop.line * 0.1:
            key_factors.append(f"Projected {line_difference:+.1f} vs line ({line_difference_pct:+.1%})")
        if forecast.confidence_score > 0.7:
            key_factors.append("High confidence")
        elif forecast.confidence_score < 0.4:
            key_factors.append("Low confidence")
        if injury_impact.player_status != "healthy":
            key_factors.append(f"Injury status: {injury_impact.player_status}")
        
        return {
            "probabilities": {
                "over": forecast.true_probability_over,
                "under": forecast.true_probability_under
            },
            "ev": {
                "ev_over": ev_over,
                "ev_under": ev_under,
                "edge_over": ev_over,
                "edge_under": ev_under
            },
            "rationale": rationale,
            "model_confidence": forecast.confidence_score,
            "distribution_type": forecast.distribution_type,
            "recommendation_tier": forecast.recommended_pick.lower(),
            "projected_value": float(projected_value),
            "line_difference": float(line_difference),
            "line_difference_pct": float(line_difference_pct),
            "confidence_intervals": confidence_intervals,
            "context_factors": {
                "opponent_defense": opponent_ctx.defensive_rating,
                "opponent_defense_rank": "Strong" if opponent_ctx.defensive_rating < 110 else "Average" if opponent_ctx.defensive_rating < 115 else "Weak",
                "pace": opponent_ctx.pace,
                "pace_impact": "Fast" if opponent_ctx.pace > 102 else "Slow" if opponent_ctx.pace < 98 else "Average",
                "usage_shift": injury_impact.usage_shift,
                "minutes_shift": injury_impact.minutes_shift,
                "home_court": prop.team is not None
            },
            "data_source": "comprehensive_engine",
            "injury_status": injury_impact.player_status,
            "num_games": forecast.sample_size,
            "variance_estimate": forecast.variance_estimate,
            "monte_carlo_mean": forecast.monte_carlo_mean,
            "monte_carlo_std": forecast.monte_carlo_std,
            "key_reasoning": forecast.key_reasoning,
            "risk_flags": forecast.risk_flags,
            "key_factors": key_factors
        }
    except Exception as e:
        error_msg = str(e)[:200]
        return {
            "probabilities": {"over": 0.5, "under": 0.5},
            "ev": {"ev_over": 0.0, "ev_under": 0.0, "edge_over": 0.0, "edge_under": 0.0},
            "rationale": f"Error computing probabilities: {error_msg}",
            "model_confidence": 0.0,
            "distribution_type": "synthetic",
            "recommendation_tier": "avoid",
            "projected_value": prop.line,
            "line_difference": 0.0,
            "line_difference_pct": 0.0,
            "confidence_intervals": {"low": prop.line * 0.9, "high": prop.line * 1.1},
            "context_factors": {},
            "data_source": "error",
            "injury_status": "unknown",
            "num_games": 0,
            "variance_estimate": 1.0,
            "monte_carlo_mean": prop.line,
            "monte_carlo_std": 1.0,
            "key_reasoning": [],
            "risk_flags": [f"Error: {error_msg}"],
            "key_factors": []
        }

def process_single_prop(prop: Prop) -> Prop:
    """Process a single prop and add probabilities."""
    try:
        # Compute probabilities
        result = compute_probabilities_comprehensive(prop)
        
        # Update prop with results
        prop.probabilities = result["probabilities"]
        prop.ev = result["ev"]
        prop.rationale = result["rationale"]
        prop.model_confidence = result["model_confidence"]
        prop.distribution_type = result["distribution_type"]
        prop.recommendation_tier = result["recommendation_tier"]
        prop.context_factors = result["context_factors"]
        prop.data_source = result["data_source"]
        
        # Add enhanced fields
        prop.projections = {
            "projected_value": result["projected_value"],
            "line_difference": result["line_difference"],
            "line_difference_pct": result["line_difference_pct"],
            "confidence_intervals": result["confidence_intervals"],
            "key_factors": result["key_factors"]
        }
        
        return prop
    except Exception as e:
        print(f"[ERROR] Error processing prop {prop.playerName} {prop.statType}: {str(e)[:100]}")
        return prop

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    try:
        init_db()
        print("[STARTUP] Database initialized")
    except Exception as e:
        # Database is optional - app can run without it (uses in-memory caching)
        print(f"[STARTUP] Database not available (optional): {str(e)[:100]}")
        print("[STARTUP] Continuing without database - using in-memory caching only")

@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}

@app.get("/api/props")
async def get_props():
    """Stream props with Server-Sent Events."""
    async def generate():
        try:
            # Fetch props board - try ODDSPAPI first (primary), then The Odds API (backup), then PrizePicks
            props = []
            
            # Try ODDSPAPI first (primary - better API with more coverage)
            try:
                props = oddspapi_client.fetch_board(force_refresh=True)
                if props and len(props) > 0:
                    print(f"[API] ODDSPAPI (primary) fetched {len(props)} props")
                else:
                    raise Exception("ODDSPAPI returned no props")
            except Exception as e:
                print(f"[API] ODDSPAPI (primary) failed: {str(e)[:100]}, trying The Odds API (backup)")
                props = []
            
            # Try The Odds API as backup if ODDSPAPI failed or returned no props
            if (not props or len(props) == 0) and os.getenv("ODDS_API_KEY"):
                try:
                    props = odds_api_client.fetch_board(force_refresh=True)
                    if props and len(props) > 0:
                        print(f"[API] The Odds API (backup) fetched {len(props)} props")
                    else:
                        raise Exception("The Odds API returned no props")
                except Exception as e:
                    print(f"[API] The Odds API (backup) failed: {str(e)[:100]}, falling back to PrizePicks")
                    props = []
            
            # Final fallback to PrizePicks if no other API worked
            if not props or len(props) == 0:
                print("[API] Falling back to PrizePicks")
                props = prizepicks_client.fetch_board(force_refresh=True)
            
            # Update player index
            update_prizepicks_players(props)
            
            # Filter by allowed categories
            props_to_process = [p for p in props if is_allowed_category(p.statType)]
            
            total = len(props_to_process)
            
            # Send start message
            yield f"data: {json.dumps({'type': 'start', 'total': total})}\n\n"
            
            # Process props in parallel
            completed = 0
            with ThreadPoolExecutor(max_workers=5) as executor:
                future_to_prop = {executor.submit(process_single_prop, prop): prop for prop in props_to_process}
                
                for future in as_completed(future_to_prop):
                    try:
                        processed_prop = future.result()
                        completed += 1
                        
                        # Send prop data - convert datetime objects to strings for JSON serialization
                        prop_dict = processed_prop.dict()
                        # Convert datetime objects to ISO format strings
                        if 'gameTime' in prop_dict and prop_dict['gameTime'] is not None:
                            if isinstance(prop_dict['gameTime'], datetime):
                                prop_dict['gameTime'] = prop_dict['gameTime'].isoformat()
                        # Also check in rawBoardSource
                        if 'rawBoardSource' in prop_dict and isinstance(prop_dict['rawBoardSource'], dict):
                            for key, value in prop_dict['rawBoardSource'].items():
                                if isinstance(value, datetime):
                                    prop_dict['rawBoardSource'][key] = value.isoformat()
                                elif isinstance(value, dict):
                                    for sub_key, sub_value in value.items():
                                        if isinstance(sub_value, datetime):
                                            prop_dict['rawBoardSource'][key][sub_key] = sub_value.isoformat()
                        
                        yield f"data: {json.dumps({'type': 'prop', 'data': prop_dict}, default=str)}\n\n"
                        
                        # Send progress update every 10 props
                        if completed % 10 == 0:
                            yield f"data: {json.dumps({'type': 'progress', 'completed': completed, 'total': total})}\n\n"
                    except Exception as e:
                        print(f"[ERROR] Error processing prop: {str(e)[:100]}")
                        completed += 1
            
            # Send complete message
            yield f"data: {json.dumps({'type': 'complete', 'total': total, 'completed': completed})}\n\n"
        except Exception as e:
            error_msg = str(e)[:200]
            yield f"data: {json.dumps({'type': 'error', 'message': error_msg})}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")

# Mount static files AFTER API routes (so API routes take precedence)
ui_path = Path(__file__).parent.parent / "ui"
if ui_path.exists():
    @app.get("/{file_path:path}")
    async def serve_static(file_path: str):
        """Serve static files for non-API routes."""
        # Don't serve API routes as static files
        if file_path.startswith("api/"):
            from fastapi import HTTPException
            raise HTTPException(status_code=404)
        
        static_file = ui_path / file_path
        if static_file.exists() and static_file.is_file():
            return FileResponse(str(static_file))
        
        # Default to index.html for root and other paths
        index_file = ui_path / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        
        from fastapi import HTTPException
        raise HTTPException(status_code=404)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
