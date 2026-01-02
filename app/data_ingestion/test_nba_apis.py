"""
Test script to evaluate different NBA API options for player game logs.
Tests: nba_api, BallDontLie, API-Basketball
"""
import requests
import time
from typing import Optional, Dict, List
import pandas as pd

def test_nba_api(player_id: str = "203468") -> Dict:
    """Test nba_api (current)"""
    try:
        from nba_api.stats.endpoints import playergamelog
        api_result = playergamelog.PlayerGameLog(player_id=player_id, season="2024-25", timeout=10)
        df = api_result.get_data_frames()[0]
        return {
            "name": "nba_api",
            "success": True,
            "games": len(df),
            "columns": list(df.columns),
            "sample": df.head(1).to_dict() if len(df) > 0 else None
        }
    except Exception as e:
        return {
            "name": "nba_api",
            "success": False,
            "error": str(e)[:200]
        }

def test_balldontlie(player_id: str = "203468") -> Dict:
    """Test BallDontLie API"""
    try:
        # BallDontLie uses different player IDs - need to search by name first
        # For now, test with a known player ID
        url = f"https://www.balldontlie.io/api/v1/stats?player_ids[]={player_id}&per_page=25"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            games = data.get("data", [])
            return {
                "name": "BallDontLie",
                "success": True,
                "games": len(games),
                "sample": games[0] if games else None,
                "note": "Uses different player IDs - needs mapping"
            }
        else:
            return {
                "name": "BallDontLie",
                "success": False,
                "error": f"HTTP {response.status_code}"
            }
    except Exception as e:
        return {
            "name": "BallDontLie",
            "success": False,
            "error": str(e)[:200]
        }

def test_api_basketball(player_name: str = "CJ McCollum") -> Dict:
    """Test API-Basketball (requires API key for free tier)"""
    try:
        # API-Basketball requires registration and API key
        # Test endpoint structure
        api_key = os.getenv("API_BASKETBALL_KEY", "")
        if not api_key:
            return {
                "name": "API-Basketball",
                "success": False,
                "error": "API key required (free tier available at api-basketball.com)",
                "note": "Requires registration for free tier"
            }
        
        # Would need to search for player first, then get stats
        # This is a placeholder - actual implementation would need API key
        return {
            "name": "API-Basketball",
            "success": False,
            "error": "API key not configured",
            "note": "Free tier available but requires registration"
        }
    except Exception as e:
        return {
            "name": "API-Basketball",
            "success": False,
            "error": str(e)[:200]
        }

if __name__ == "__main__":
    import os
    print("Testing NBA API options...")
    print("=" * 50)
    
    # Test nba_api
    print("\n1. Testing nba_api (current)...")
    result1 = test_nba_api()
    print(f"   Success: {result1['success']}")
    if result1['success']:
        print(f"   Games found: {result1['games']}")
    else:
        print(f"   Error: {result1.get('error', 'Unknown')}")
    
    time.sleep(2)
    
    # Test BallDontLie
    print("\n2. Testing BallDontLie...")
    result2 = test_balldontlie()
    print(f"   Success: {result2['success']}")
    if result2['success']:
        print(f"   Games found: {result2['games']}")
        print(f"   Note: {result2.get('note', '')}")
    else:
        print(f"   Error: {result2.get('error', 'Unknown')}")
    
    time.sleep(2)
    
    # Test API-Basketball
    print("\n3. Testing API-Basketball...")
    result3 = test_api_basketball()
    print(f"   Success: {result3['success']}")
    if not result3['success']:
        print(f"   Error: {result3.get('error', 'Unknown')}")
        print(f"   Note: {result3.get('note', '')}")
    
    print("\n" + "=" * 50)
    print("RECOMMENDATION:")
    if result1['success']:
        print("✓ nba_api works - keep as primary")
    else:
        print("✗ nba_api failing - rate limited")
    
    if result2['success']:
        print("✓ BallDontLie works - good backup option")
    else:
        print("✗ BallDontLie needs player ID mapping")

