from __future__ import annotations

from functools import lru_cache
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple, List
import time
import threading

import pandas as pd
import requests
from nba_api.stats.static import players
from nba_api.stats.endpoints import playergamelog

# Semaphore to limit concurrent NBA API calls (reduced to 1 to avoid rate limiting)
# NBA API has VERY strict rate limits - too many concurrent requests cause JSONDecodeError
# Request deduplication ensures we don't make duplicate calls
# With 1 worker and 1s delays, we make ~1 request/second max (very conservative)
# NOTE: If still failing, the NBA API may be temporarily blocking your IP - wait 10-15 minutes
_nba_api_semaphore = threading.Semaphore(1)

# Request deduplication: track in-flight player fetches to avoid duplicate API calls
# If multiple props for the same player are processed simultaneously, only one will fetch
_player_fetch_locks: Dict[str, threading.Lock] = {}
_player_fetch_results: Dict[str, tuple] = {}  # player_id -> (result, timestamp)
_player_fetch_lock = threading.Lock()  # Protects the dictionaries above

# Removed negative cache - all players in PrizePicks should exist, so we need to find them


# Cache for PrizePicks-specific player index (only players in props)
_prizepicks_player_index: Optional[Dict[str, Dict]] = None
_prizepicks_player_names: Optional[set] = None

def _build_prizepicks_player_index(player_names: set) -> Dict[str, Dict]:
    """
    Build a player index ONLY for players in PrizePicks props.
    This is much faster than loading all NBA players.
    """
    idx = {}
    if not player_names:
        return idx
    
    try:
        from nba_api.stats.static import players as nba_players
        all_players = nba_players.get_players()
        
        # Only process players whose names match PrizePicks players
        player_names_lower = {name.lower().strip() for name in player_names if name}
        
        for p in all_players:
            full_name = p.get("full_name", "").lower()
            if not full_name:
                continue
            
            # Check if this player is in PrizePicks props
            # Match by full name or first+last name
            name_parts = full_name.split()
            first_last = f"{name_parts[0]} {name_parts[-1]}" if len(name_parts) >= 2 else full_name
            
            # Check if any PrizePicks name matches this player
            is_in_prizepicks = (
                full_name in player_names_lower or
                first_last in player_names_lower or
                any(pp_name in full_name or full_name in pp_name for pp_name in player_names_lower)
            )
            
            if not is_in_prizepicks:
                continue  # Skip players not in PrizePicks
            
            team_id = p.get("team_id")
            
            # Add exact full name
            key = (full_name, team_id)
            idx[key] = p
            idx[(full_name, None)] = p
            
            # Add name variations
            if len(name_parts) >= 2:
                first_name = name_parts[0]
                last_name = name_parts[-1]
                
                # Add "First Last" (without middle names/suffixes)
                first_last = f"{first_name} {last_name}"
                idx[(first_last, team_id)] = p
                idx[(first_last, None)] = p
                
                # Handle "Jr.", "Sr.", "II", "III" variations
                if name_parts[-1] in ["jr", "sr", "ii", "iii", "iv", "jr.", "sr.", "ii.", "iii.", "iv."]:
                    base_name = " ".join(name_parts[:-1])
                    idx[(base_name, team_id)] = p
                    idx[(base_name, None)] = p
                
                # Add "F. Last" format (e.g., "C.J. McCollum" -> "c. mccollum")
                if len(first_name) > 1:
                    first_initial = first_name[0]
                    initial_last = f"{first_initial}. {last_name}"
                    idx[(initial_last, team_id)] = p
                    idx[(initial_last, None)] = p
                    # Also without period
                    initial_last_no_period = f"{first_initial} {last_name}"
                    idx[(initial_last_no_period, team_id)] = p
                    idx[(initial_last_no_period, None)] = p
                
                # Add "FirstInitialLast" (no space, e.g., "cmccollum")
                if len(first_name) > 0:
                    first_initial = first_name[0]
                    initial_last_compact = f"{first_initial}{last_name}"
                    idx[(initial_last_compact, team_id)] = p
                    idx[(initial_last_compact, None)] = p
    except Exception as e:
        print(f"[DATA] Error building PrizePicks player index: {e}")
        # Fall back to empty index, will use full index
    
    return idx

@lru_cache(maxsize=1)
def _player_index() -> Dict[str, Dict]:
    """
    Build full player index (fallback when PrizePicks index doesn't have a player).
    Only used if PrizePicks-specific index doesn't find the player.
    """
    idx = {}
    # Get all players (active and inactive) to handle injured players
    all_players = players.get_players()  # Gets all players, not just active
    
    # NOTE: commonallplayers endpoint is disabled - it's returning empty/invalid JSON
    # The NBA API might be rate-limiting or blocking these requests
    # We'll rely on the static players list for now
    
    for p in all_players:
        full_name = p.get("full_name", "").lower()
        if not full_name:
            continue
        team_id = p.get("team_id")
        
        # Add exact full name
        key = (full_name, team_id)
        idx[key] = p
        idx[(full_name, None)] = p
        
        # Add name variations
        name_parts = full_name.split()
        if len(name_parts) >= 2:
            first_name = name_parts[0]
            last_name = name_parts[-1]
            
            # Add "First Last" (without middle names/suffixes)
            first_last = f"{first_name} {last_name}"
            idx[(first_last, team_id)] = p
            idx[(first_last, None)] = p
            
            # Handle "Jr.", "Sr.", "II", "III" variations
            if name_parts[-1] in ["jr", "sr", "ii", "iii", "iv", "jr.", "sr.", "ii.", "iii.", "iv."]:
                base_name = " ".join(name_parts[:-1])
                idx[(base_name, team_id)] = p
                idx[(base_name, None)] = p
            
            # Add "F. Last" format (e.g., "C.J. McCollum" -> "c. mccollum")
            if len(first_name) > 1:
                first_initial = first_name[0]
                initial_last = f"{first_initial}. {last_name}"
                idx[(initial_last, team_id)] = p
                idx[(initial_last, None)] = p
                # Also without period
                initial_last_no_period = f"{first_initial} {last_name}"
                idx[(initial_last_no_period, team_id)] = p
                idx[(initial_last_no_period, None)] = p
            
            # Add "FirstInitialLast" (no space, e.g., "cmccollum")
            if len(first_name) > 0:
                first_initial = first_name[0]
                initial_last_compact = f"{first_initial}{last_name}"
                idx[(initial_last_compact, team_id)] = p
                idx[(initial_last_compact, None)] = p
    
    return idx


# Manual mapping for known rookies not yet in NBA API static list
# These are 2024-25 season rookies that may not be in the static list yet
# Format: "player name (lowercase)": NBA Official Stats API ID (int)
# If a player is not in this mapping and not in the static list, they will be skipped
_ROOKIE_PLAYER_MAPPING = {
    "alex sarr": 1642259,  # 2024 #2 pick - Washington Wizards
    "noah clowney": 1641730,  # 2023 #21 pick - Brooklyn Nets
    "bilal coulibaly": 1641731,  # 2023 #7 pick - Washington Wizards
    "egor dëmin": 1642856,  # 2024 pick - Brooklyn Nets
    # "danny wolf": None,  # No NBA.com Player ID available - will be skipped
}


def _verify_player_id(player_id: str, input_name_lower: str, matched_name: str = None) -> bool:
    """Verify that the returned player ID actually matches the input name"""
    try:
        from nba_api.stats.static import players as nba_players
        all_players = nba_players.get_players()
        for p in all_players:
            if str(p.get("id")) == str(player_id):
                nba_name = p.get("full_name", "").lower()
                # Check if names match (exact or normalized)
                if nba_name == input_name_lower:
                    return True
                # Check if first and last name match
                input_parts = input_name_lower.split()
                nba_parts = nba_name.split()
                if len(input_parts) >= 2 and len(nba_parts) >= 2:
                    if input_parts[-1] == nba_parts[-1] and input_parts[0][0] == nba_parts[0][0]:
                        return True
                return False
    except:
        return True  # If verification fails, assume it's correct to avoid blocking
    return False


def update_prizepicks_players(props: List) -> None:
    """
    Update the PrizePicks-specific player index with players from current props.
    This should be called when props are fetched to build an optimized index.
    """
    global _prizepicks_player_index, _prizepicks_player_names
    
    # Extract unique player names from props
    player_names = set()
    for prop in props:
        if hasattr(prop, 'playerName') and prop.playerName:
            player_names.add(prop.playerName)
        elif isinstance(prop, dict) and 'playerName' in prop:
            player_names.add(prop['playerName'])
    
    # Only rebuild if player names changed
    if player_names != _prizepicks_player_names:
        _prizepicks_player_names = player_names
        _prizepicks_player_index = _build_prizepicks_player_index(player_names)
        print(f"[DATA] Built PrizePicks player index with {len(_prizepicks_player_index)} entries for {len(player_names)} unique players")

def find_player_id(name: str, team_id: Optional[int] = None) -> Optional[str]:
    # #region agent log
    import json
    log_path = "/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log"
    try:
        with open(log_path, "a") as f:
            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"A,B,C,D,E","location":"nba_stats.py:find_player_id","message":"find_player_id entry","data":{"input_name":name,"input_name_lower":name.lower().strip(),"team_id":team_id},"timestamp":int(time.time()*1000)})+"\n")
    except: pass
    # #endregion
    
    name_lower = name.lower().strip()
    match_strategy = None
    
    # Check manual rookie mapping first
    if name_lower in _ROOKIE_PLAYER_MAPPING:
        mapped_id = _ROOKIE_PLAYER_MAPPING.get(name_lower)
        if mapped_id:
            match_strategy = "rookie_mapping"
            result_id = str(mapped_id)
            is_valid = _verify_player_id(result_id, name_lower)
            # #region agent log
            try:
                with open(log_path, "a") as f:
                    f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"A","location":"nba_stats.py:find_player_id","message":"find_player_id success - rookie mapping","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
            except: pass
            # #endregion
            return result_id
        # If None, continue to normal lookup (might be in static list now)
    
    # Try PrizePicks-specific index first (much faster - only searches relevant players)
    idx = None
    if _prizepicks_player_index is not None:
        idx = _prizepicks_player_index
        # Try lookup in PrizePicks index first
        # (matching logic will be done below)
    
    # Fall back to full index if PrizePicks index doesn't have the player
    # or if PrizePicks index hasn't been built yet
    if idx is None or len(idx) == 0:
        idx = _player_index()
    
    # Normalize special characters for better matching (e.g., ö -> o, é -> e)
    import unicodedata
    def normalize_name(n):
        # Remove accents and special characters
        n = unicodedata.normalize('NFKD', n)
        n = ''.join(c for c in n if not unicodedata.combining(c))
        return n.lower()
    
    name_normalized = normalize_name(name_lower)
    
    # Try exact match first
    key = (name_lower, team_id)
    if key in idx:
        match_strategy = "exact_match_with_team"
        result_id = idx[key]["id"]
        is_valid = _verify_player_id(result_id, name_lower, idx[key].get("full_name"))
        # #region agent log
        try:
            with open(log_path, "a") as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"A","location":"nba_stats.py:find_player_id","message":"find_player_id success - exact match with team","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_name":idx[key].get("full_name"),"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
        return result_id
    
    # Try without team_id
    key_no_team = (name_lower, None)
    if key_no_team in idx:
        match_strategy = "exact_match_no_team"
        result_id = idx[key_no_team]["id"]
        is_valid = _verify_player_id(result_id, name_lower, idx[key_no_team].get("full_name"))
        # #region agent log
        try:
            with open(log_path, "a") as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"A","location":"nba_stats.py:find_player_id","message":"find_player_id success - exact match no team","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_name":idx[key_no_team].get("full_name"),"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
        return result_id
    
    # Try normalized matching (handles special characters like ö -> o)
    for (player_name, _), player_data in idx.items():
        player_name_normalized = normalize_name(player_name)
        if name_normalized == player_name_normalized:
            match_strategy = "normalized_match"
            result_id = player_data["id"]
            is_valid = _verify_player_id(result_id, name_lower, player_name)
            # #region agent log
            try:
                with open(log_path, "a") as f:
                    f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"C","location":"nba_stats.py:find_player_id","message":"find_player_id success - normalized match","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
            except: pass
            # #endregion
            return result_id
    
    # Try first name + last name matching (handles "CJ McCollum" vs "C.J. McCollum")
    name_parts = name_lower.split()
    if len(name_parts) >= 2:
        first_name = name_parts[0]
        last_name = name_parts[-1]
        
        # Remove periods and normalize (e.g., "c.j." -> "cj")
        first_name_clean = first_name.replace(".", "").replace("-", "").replace("'", "")
        
        # Try matching first initial + last name
        if len(first_name) == 1 or (len(first_name) == 2 and first_name.endswith('.')):
            for (player_name, _), player_data in idx.items():
                player_parts = player_name.split()
                if len(player_parts) >= 2:
                    player_first = player_parts[0]
                    player_last = player_parts[-1]
                    player_first_clean = player_first.replace(".", "").replace("-", "").replace("'", "")
                    # Match if first initial matches and last name matches
                    if (player_first[0] == first_name[0] or first_name[0] == player_first[0]) and player_last == last_name:
                        match_strategy = "first_initial_match"
                        result_id = str(player_data["id"])
                        is_valid = _verify_player_id(result_id, name_lower, player_name)
                        # #region agent log
                        try:
                            with open(log_path, "a") as f:
                                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"B","location":"nba_stats.py:find_player_id","message":"find_player_id success - first initial match","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
                        except: pass
                        # #endregion
                        return result_id
        
        # Try matching first name + last name (exact, with normalization)
        first_last = f"{first_name} {last_name}"
        first_last_clean = f"{first_name_clean} {last_name}"
        for (player_name, _), player_data in idx.items():
            player_parts = player_name.split()
            if len(player_parts) >= 2:
                player_first = player_parts[0]
                player_last = player_parts[-1]
                player_first_clean = player_first.replace(".", "").replace("-", "").replace("'", "")
                player_first_last = f"{player_first} {player_last}"
                player_first_last_clean = f"{player_first_clean} {player_last}"
                
                # Try exact match
                if first_last == player_first_last:
                    match_strategy = "first_last_match"
                    result_id = player_data["id"]
                    is_valid = _verify_player_id(result_id, name_lower, player_name)
                    # #region agent log
                    try:
                        with open(log_path, "a") as f:
                            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"A","location":"nba_stats.py:find_player_id","message":"find_player_id success - first last match","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
                    except: pass
                    # #endregion
                    return result_id
                
                # Try normalized match (handles "CJ" vs "C.J.")
                if first_last_clean == player_first_last_clean:
                    match_strategy = "first_last_normalized_match"
                    result_id = player_data["id"]
                    is_valid = _verify_player_id(result_id, name_lower, player_name)
                    # #region agent log
                    try:
                        with open(log_path, "a") as f:
                            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"A","location":"nba_stats.py:find_player_id","message":"find_player_id success - first last normalized match","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
                    except: pass
                    # #endregion
                    return result_id
    
    # Try fuzzy matching - check if name contains or is contained in any player name
    for (player_name, _), player_data in idx.items():
        if name_lower in player_name or player_name in name_lower:
            match_strategy = "fuzzy_match"
            result_id = player_data["id"]
            is_valid = _verify_player_id(result_id, name_lower, player_name)
            # #region agent log
            try:
                with open(log_path, "a") as f:
                    f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"B","location":"nba_stats.py:find_player_id","message":"find_player_id success - fuzzy match","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
            except: pass
            # #endregion
            return result_id
    
    # Try normalized fuzzy matching
    for (player_name, _), player_data in idx.items():
        player_name_normalized = normalize_name(player_name)
        if name_normalized in player_name_normalized or player_name_normalized in name_normalized:
            match_strategy = "normalized_fuzzy_match"
            result_id = str(player_data["id"])
            is_valid = _verify_player_id(result_id, name_lower, player_name)
            # #region agent log
            try:
                with open(log_path, "a") as f:
                    f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"C","location":"nba_stats.py:find_player_id","message":"find_player_id success - normalized fuzzy match","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
            except: pass
            # #endregion
            return result_id
    
    # Try Levenshtein-like matching for similar names (e.g., "Alex Sarr" might be close to something)
    # Simple similarity: check if first and last name parts match
    name_parts = name_lower.split()
    if len(name_parts) >= 2:
        first_part = name_parts[0]
        last_part = name_parts[-1]
        for (player_name, _), player_data in idx.items():
            player_parts = player_name.split()
            if len(player_parts) >= 2:
                player_first = player_parts[0]
                player_last = player_parts[-1]
                # If first name starts with same letter and last name matches, it's likely the same player
                if first_part[0] == player_first[0] and last_part == player_last:
                    match_strategy = "levenshtein_first_initial"
                    result_id = player_data["id"]
                    is_valid = _verify_player_id(result_id, name_lower, player_name)
                    # #region agent log
                    try:
                        with open(log_path, "a") as f:
                            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"B","location":"nba_stats.py:find_player_id","message":"find_player_id success - levenshtein first initial","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
                    except: pass
                    # #endregion
                    return result_id
                # Or if last name matches and first name is similar
                if last_part == player_last and (first_part in player_first or player_first in first_part):
                    match_strategy = "levenshtein_first_similar"
                    result_id = player_data["id"]
                    is_valid = _verify_player_id(result_id, name_lower, player_name)
                    # #region agent log
                    try:
                        with open(log_path, "a") as f:
                            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"B","location":"nba_stats.py:find_player_id","message":"find_player_id success - levenshtein first similar","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
                    except: pass
                    # #endregion
                    return result_id
    
    # Last resort: Try searching NBA API directly for players with similar names
    # This handles cases where the static list might be outdated (e.g., rookies)
    try:
        name_parts = name_lower.split()
        if len(name_parts) >= 2:
            first_name = name_parts[0]
            last_name = name_parts[-1]
            
            # Try to get fresh player list (bypass cache)
            # Clear the cache to force refresh
            _player_index.cache_clear()
            fresh_idx = _player_index()
            
            # Search in fresh index
            for (player_name, _), player_data in fresh_idx.items():
                player_parts = player_name.split()
                if len(player_parts) >= 2:
                    player_first = player_parts[0]
                    player_last = player_parts[-1]
                    # Match if last name matches and first name starts with same letter
                    if player_last == last_name and (first_name[0] == player_first[0] or first_name in player_first or player_first in first_name):
                        match_strategy = "fresh_index_match"
                        result_id = str(player_data["id"])
                        is_valid = _verify_player_id(result_id, name_lower, player_name)
                        # #region agent log
                        try:
                            with open(log_path, "a") as f:
                                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"D","location":"nba_stats.py:find_player_id","message":"find_player_id success - fresh index match","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
                        except: pass
                        # #endregion
                        return result_id
            
            # Also try direct API call to get all players again (in case cache is stale)
            try:
                from nba_api.stats.static import players as nba_players
                all_players_direct = nba_players.get_players()
                for p in all_players_direct:
                    player_full_name = p.get("full_name", "").lower()
                    player_parts = player_full_name.split()
                    if len(player_parts) >= 2:
                        player_first = player_parts[0]
                        player_last = player_parts[-1]
                        # Match if last name matches exactly and first name is similar
                        if player_last == last_name:
                            # Check first name similarity
                            if (first_name[0] == player_first[0] or 
                                first_name in player_first or 
                                player_first in first_name or
                                abs(len(first_name) - len(player_first)) <= 2):
                                match_strategy = "direct_api_match"
                                result_id = str(p.get("id"))
                                is_valid = _verify_player_id(result_id, name_lower, player_full_name)
                                # #region agent log
                                try:
                                    with open(log_path, "a") as f:
                                        f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"D","location":"nba_stats.py:find_player_id","message":"find_player_id success - direct API match","data":{"input_name":name,"returned_id":result_id,"match_strategy":match_strategy,"matched_player_name":player_full_name,"is_valid":is_valid},"timestamp":int(time.time()*1000)})+"\n")
                                except: pass
                                # #endregion
                                return result_id
            except Exception:
                pass
    except Exception as e:
        pass
    
    # Note: Rookie mapping is already checked at the beginning of this function
    # If we reach here, the player was not found in static list or rookie mapping
    
    # Log failed lookup for debugging - log ALL failures to verify correctness
    if not hasattr(find_player_id, '_logged_missing'):
        find_player_id._logged_missing = set()
    
    # Log all failures (not just first 20) to verify all player IDs
    if name_lower not in find_player_id._logged_missing:
        find_player_id._logged_missing.add(name_lower)
        try:
            with open(log_path, "a") as f:
                # Sample a few player names from index for comparison
                sample_names = [pname for (pname, _) in list(idx.keys())[:20]]
                # Find similar names (same last name)
                name_parts = name_lower.split()
                similar_names = []
                if len(name_parts) >= 2:
                    last_name = name_parts[-1]
                    for (pname, _) in idx.keys():
                        if last_name in pname or pname.endswith(last_name):
                            similar_names.append(pname)
                            if len(similar_names) >= 10:
                                break
                
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"E","location":"nba_stats.py:find_player_id","message":"find_player_id failure - player not found","data":{"input_name":name,"search_name_lower":name_lower,"team_id":team_id,"sample_player_names":sample_names[:10],"similar_names":similar_names[:10],"total_players_in_index":len(idx)},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
    
    # #region agent log
    try:
        with open(log_path, "a") as f:
            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"E","location":"nba_stats.py:find_player_id","message":"find_player_id exit - returning None","data":{"input_name":name},"timestamp":int(time.time()*1000)})+"\n")
    except: pass
    # #endregion
    
    return None


# Cache player game logs for 24 hours (86400 seconds) to avoid repeated API calls
# Increased from 1 hour since game logs don't change frequently
# Cache key includes season to prevent mixing data from different seasons
_player_gamelog_cache: Dict[str, tuple] = {}  # (player_id, season) -> (gamelog_df, stats_dict, timestamp)

# Load persistent cache from disk on startup
try:
    from app.data_ingestion.persistent_cache import load_persistent_cache, save_persistent_cache, get_cache_key, should_invalidate_cache
    _player_gamelog_cache = load_persistent_cache()
    print(f"[CACHE] Loaded {len(_player_gamelog_cache)} cached game logs from disk")
except Exception as e:
    print(f"[CACHE] Could not load persistent cache: {str(e)[:100]}")
    _player_gamelog_cache = {}

def recent_gamelog_stats(player_id: str, last_n: int = 10, cache_ttl: int = 86400, use_cache_only: bool = False) -> tuple[Optional[pd.DataFrame], Dict[str, float]]:
    """
    Fetch recent game log DataFrame and stats with caching.
    Returns (gamelog_df, stats_dict).
    If use_cache_only=True, only returns cached data (no API calls).
    Returns (None, {}) if insufficient data or error.
    
    Note: For dual-period analysis, fetch with last_n=10, then slice to get last 5.
    """
    
    # Determine current season dynamically based on date
    from datetime import datetime
    now = datetime.now()
    # NBA season runs from October to June
    # If it's October-December, we're in the new season (e.g., Oct 2024 = 2024-25)
    # If it's January-June, we're still in the same season
    # If it's July-September, we're in the off-season, use previous season
    if now.month >= 10:
        # October-December: new season started
        current_season = f"{now.year}-{str(now.year + 1)[2:]}"
    elif now.month >= 7:
        # July-September: off-season, use previous season
        current_season = f"{now.year - 1}-{str(now.year)[2:]}"
    else:
        # January-June: still in current season
        current_season = f"{now.year - 1}-{str(now.year)[2:]}"
    
    # Also determine previous season for fallback
    if now.month >= 10:
        previous_season = f"{now.year - 1}-{str(now.year)[2:]}"
    else:
        previous_season = f"{now.year - 2}-{str(now.year - 1)[2:]}"
    
    # Check cache first (database or in-memory) - BEFORE any locking
    # Try both current and previous season in cache
    from app.database.cache_adapter import HybridCacheAdapter
    
    # Try current season cache first
    cached_result = HybridCacheAdapter.get_player_games(
        player_id, current_season, last_n, _player_gamelog_cache, cache_ttl
    )
    if cached_result:
        gl_df, stats = cached_result
        if gl_df is not None and len(gl_df) >= 1:
            return gl_df, stats
    
    # Try previous season cache as fallback
    if previous_season != current_season:
        cached_result = HybridCacheAdapter.get_player_games(
            player_id, previous_season, last_n, _player_gamelog_cache, cache_ttl
    )
    if cached_result:
        gl_df, stats = cached_result
        if gl_df is not None and len(gl_df) >= 1:
            return gl_df, stats
    
    # If cache-only mode, return empty (will use synthetic data)
    if use_cache_only:
        return None, {}
    
    # Wrap the rest of the function in try-except to catch all errors
    try:
        # Request deduplication: if another thread is already fetching this player, wait for it
        with _player_fetch_lock:
            if player_id in _player_fetch_results:
                # Another thread is fetching or just finished - check if result is recent
                result_gl, result_stats, result_timestamp = _player_fetch_results[player_id]
                if time.time() - result_timestamp < 5.0:  # Result is less than 5 seconds old
                    # Use the result from the other thread
                    if result_gl is not None and len(result_gl) >= 1:
                        if last_n < len(result_gl):
                            return result_gl.tail(last_n), result_stats
                        return result_gl, result_stats
            
            # Check if a fetch is in progress
            if player_id not in _player_fetch_locks:
                _player_fetch_locks[player_id] = threading.Lock()
            
            player_lock = _player_fetch_locks[player_id]
        
        # Acquire player-specific lock (only one thread per player can fetch)
        # Keep lock during entire fetch to prevent duplicate API calls
        with player_lock:
            # Double-check cache after acquiring lock (another thread might have fetched)
            cache_key = f"{player_id}_{current_season}"
            if cache_key in _player_gamelog_cache:
                cached_data = _player_gamelog_cache[cache_key]
                # Handle both old format (df, stats, timestamp) and new format
                if len(cached_data) == 3:
                    gl_df, stats, timestamp = cached_data
                else:
                    gl_df, stats = cached_data
                    timestamp = time.time() - cache_ttl + 1  # Assume valid if old format
                
                # Use smart cache invalidation
                if not should_invalidate_cache(gl_df, timestamp, cache_ttl):
                    if gl_df is not None and len(gl_df) >= 1:
                        if last_n < len(gl_df):
                            return gl_df.tail(last_n), stats
                        return gl_df, stats
            
            # Check if another thread just finished while we were waiting
            with _player_fetch_lock:
                if player_id in _player_fetch_results:
                    result_gl, result_stats, result_timestamp = _player_fetch_results[player_id]
                    if time.time() - result_timestamp < 5.0:
                        if result_gl is not None and len(result_gl) >= 1:
                            if last_n < len(result_gl):
                                return result_gl.tail(last_n), result_stats
                            return result_gl, result_stats
            
            # Try current season first, then fallback to previous season if needed
            print(f"[DATA] Attempting to fetch current season {current_season} for player {player_id}...")
            
            gl = None
            season_used = None
            
            # Try current season first
            seasons_to_try = [current_season]
            # If current season has no data, try previous season as fallback
            if previous_season != current_season:
                seasons_to_try.append(previous_season)
            
            for season in seasons_to_try:
            try:
                print(f"[DATA] Attempting to fetch {season} for player {player_id}...")
                
                # Try API call with retry logic and semaphore to limit concurrent calls
                gl_temp = None
                max_retries = 2
                for retry in range(max_retries):
                    try:
                        # Acquire semaphore to limit concurrent API calls
                        with _nba_api_semaphore:
                                # Add delay to avoid rate limiting (NBA API is very strict)
                                # Increased delay to 1s to avoid overwhelming the API
                                # Very conservative: 1 request per second max
                                time.sleep(1.0)  # 1 second delay between requests
                            # NBA API call - timeout is handled by underlying requests library
                                try:
                                    # Try to get the raw response to check status code
                                    # nba_api doesn't support headers parameter directly, but uses requests internally
                                    # The library should handle headers automatically
                            api_result = playergamelog.PlayerGameLog(
                                player_id=player_id, 
                                        season=season,
                                        timeout=30  # 30 second timeout
                            )
                                    
                                    # Check if we got a valid response
                                    try:
                            gl_temp = api_result.get_data_frames()[0]
                                    except Exception as df_error:
                                        # Try to get raw response to see what we got
                                        try:
                                            raw_json = api_result.get_json()
                                            if not raw_json or raw_json == "":
                                                raise ValueError("Empty JSON response from NBA API")
                                        except Exception as json_error:
                                            error_str = str(json_error)
                                            if "JSONDecodeError" in error_str or "Expecting value" in error_str:
                                                print(f"[DATA] NBA API returned empty/invalid JSON for player {player_id} in {season} - likely rate limited")
                                                # Wait longer before retry if rate limited
                                                if retry < max_retries - 1:
                                                    wait_time = 5.0 * (retry + 1)  # 5s, 10s waits
                                                    print(f"[DATA] Waiting {wait_time}s before retry due to rate limiting...")
                                                    time.sleep(wait_time)
                                            raise
                                        raise
                                except Exception as e:
                                    # Log the actual response if available
                                    error_str = str(e)
                                    if "JSONDecodeError" in error_str or "Expecting value" in error_str:
                                        print(f"[DATA] NBA API returned empty/invalid JSON for player {player_id} in {season} - likely rate limited or API down")
                                    raise
                            # Debug: log available columns for stat extraction
                            if gl_temp is not None and not gl_temp.empty and retry == 0:
                                relevant_cols = [c for c in gl_temp.columns if any(x in c.upper() for x in ["FGA", "FG3", "FGM", "PTS", "REB", "AST"])]
                                if relevant_cols:
                                    print(f"[DATA] NBA API columns for {player_id}: {relevant_cols[:10]}...")
                        break  # Success, exit retry loop
                    except Exception as api_error:
                            error_type = type(api_error).__name__
                            error_msg = str(api_error)[:200]
                        if retry < max_retries - 1:
                                # Log retries for debugging
                                print(f"[DATA] NBA API error for player {player_id} in {season} (retry {retry + 1}/{max_retries}): {error_type}: {error_msg}")
                                # Exponential backoff: 1s, 2s delays for rate limiting
                                time.sleep(1.0 * (retry + 1))
                        else:
                                # Log final failure with full error details
                                print(f"[DATA] NBA API failed for player {player_id} in {season} after {max_retries} retries: {error_type}: {error_msg}")
                                # Continue to next season instead of raising
                                continue
                
                # Check if we got data
                if gl_temp is None:
                    print(f"[DATA] Player {player_id} - API returned None for {season}")
                        continue  # Try next season
                elif gl_temp.empty:
                    print(f"[DATA] Player {player_id} - API returned empty DataFrame for {season}")
                        continue  # Try next season
                else:
                    num_games = len(gl_temp)
                    print(f"[DATA] API returned {num_games} games for player {player_id} from {season}")
                    
                    # Use any games available - even 1 game is enough
                    if num_games >= 1:
                        gl = gl_temp
                            season_used = season
                            if season != current_season:
                                print(f"[DATA] ✓ Using {num_games} games from previous season {season} (current season {current_season} has no data)")
                            else:
                        print(f"[DATA] ✓ Successfully fetched {num_games} games for player {player_id} from {season}")
                            break  # Found data, exit season loop
                    else:
                        print(f"[DATA] Player {player_id} has {num_games} games in {season} (need 1+)")
                            continue  # Try next season
                        
            except Exception as e:
                    # Log error but continue to next season
                error_msg = str(e)[:200]  # Truncate long error messages
                error_type = type(e).__name__
                print(f"[DATA] Error fetching {season} for player {player_id} ({error_type}): {error_msg}")
                    continue  # Try next season
            
            # If no data found in any season, try BallDontLie API as fallback
            if gl is None or gl.empty:
                print(f"[DATA] NBA API failed for player {player_id}, trying BallDontLie API as fallback...")
                
                # Try BallDontLie fallback
                try:
                    from app.data_ingestion.balldontlie_client import fetch_player_games_balldontlie
                    
                    # Get player name from ID for BallDontLie search
                    player_name = None
                    all_players = players.get_players()
                    for p in all_players:
                        if str(p.get("id")) == str(player_id):
                            player_name = p.get("full_name", "")
                            break
                    
                    if player_name:
                        bdl_df = fetch_player_games_balldontlie(player_name, player_id, last_n=last_n)
                        if bdl_df is not None and len(bdl_df) > 0:
                            gl = bdl_df
                            print(f"[DATA] ✓ BallDontLie API provided {len(gl)} games for {player_name} (fallback successful)")
                        else:
                            print(f"[DATA] BallDontLie fallback also failed for {player_name}")
                    else:
                        print(f"[DATA] Could not find player name for ID {player_id} to use BallDontLie fallback")
                except Exception as fallback_error:
                    print(f"[DATA] BallDontLie fallback error: {str(fallback_error)[:100]}")
                
                if gl is None or gl.empty:
                    print(f"[DATA] No game log data found for player {player_id} in {current_season} or {previous_season}")
                    print(f"[DATA] NOTE: Both NBA API and BallDontLie failed.")
                    print(f"[DATA] SUGGESTION: Wait 10-15 minutes and try again, or use cached data if available.")
                # Store empty result for request deduplication
                with _player_fetch_lock:
                    _player_fetch_results[player_id] = (None, {}, time.time())
                return None, {}
            
            # Use the season we found data for (could be current or previous)
            season = season_used if season_used else current_season
            
            gl["GAME_DATE"] = pd.to_datetime(gl["GAME_DATE"])
            gl = gl.sort_values("GAME_DATE")
            
            # Use whatever games we have - even 1 game is better than nothing
            # We'll compute probabilities with whatever data is available
            if len(gl) < 1:
                print(f"[DATA] Player {player_id} has no games in {current_season}")
                return None, {}
            
            if len(gl) < 3:
                print(f"[DATA] ⚠ Player {player_id} has only {len(gl)} games in {current_season} (will use available data)")
            elif len(gl) < 5:
                print(f"[DATA] ⚠ Player {player_id} has {len(gl)} games (prefer 5+, but using available data)")
            
            # Take last_n games (but cache full 10 for dual-period analysis)
            gl_final = gl.tail(last_n)
            
            # Calculate mean stats from the returned slice
            mean = gl_final[["PTS", "REB", "AST", "FG3M", "STL", "BLK", "TOV", "FGA", "FTA"]].mean()
            stats = {
                "pts": float(mean.get("PTS", 0)),
                "reb": float(mean.get("REB", 0)),
                "ast": float(mean.get("AST", 0)),
                "fg3m": float(mean.get("FG3M", 0)),
                "stl": float(mean.get("STL", 0)),
                "blk": float(mean.get("BLK", 0)),
                "tov": float(mean.get("TOV", 0)),
                "fga": float(mean.get("FGA", 0)),
                "fta": float(mean.get("FTA", 0)),
            }
            
            # Save to cache (database + in-memory)
            # Get player name for database storage
            from app.data_ingestion.nba_stats import find_player_id
            player_name = "Unknown"  # Will be set from API response if available
            try:
                from nba_api.stats.static import players
                player_list = players.get_players()
                for p in player_list:
                    if p.get("id") == int(player_id):
                        player_name = p.get("full_name", "Unknown")
                        break
            except:
                pass
            
            # Save to database (if available) and in-memory cache
            # Use the season we actually found data for
            from app.database.cache_adapter import HybridCacheAdapter
            HybridCacheAdapter.save_player_games(
                player_id, player_name, season, gl, stats, _player_gamelog_cache, cache_ttl
            )
            
            # Also save to persistent disk cache
            try:
                cache_key = f"{player_id}_{season}"
                # Update cache format to include timestamp (HybridCacheAdapter uses different format)
                _player_gamelog_cache[cache_key] = (gl, stats, time.time())
                # Periodically save to disk (every 10 saves)
                if len(_player_gamelog_cache) % 10 == 0:
                    save_persistent_cache(_player_gamelog_cache)
            except Exception as e:
                print(f"[CACHE] Error saving to persistent cache: {str(e)[:100]}")
            
            # Store result for request deduplication (other threads waiting can use this)
            with _player_fetch_lock:
                _player_fetch_results[player_id] = (gl_final, stats, time.time())
                # Clean up old results (older than 10 seconds)
                keys_to_remove = [k for k, (_, _, ts) in _player_fetch_results.items() if time.time() - ts > 10.0]
                for k in keys_to_remove:
                    del _player_fetch_results[k]
            
            return gl_final, stats
    except Exception as e:
        # Log the actual error for debugging
        error_msg = str(e)[:200]  # Truncate long error messages
        error_type = type(e).__name__
        print(f"[DATA] Exception in recent_gamelog_stats for player {player_id} ({error_type}): {error_msg}")
        import traceback
        print(f"[DATA] Full traceback: {traceback.format_exc()[:500]}")
        
        # Store error result for request deduplication (so other threads don't retry immediately)
        with _player_fetch_lock:
            _player_fetch_results[player_id] = (None, {}, time.time())
        
        return None, {}

