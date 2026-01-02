from __future__ import annotations

import os
import time
from datetime import datetime
from typing import Dict, List, Iterable
import requests
from requests import HTTPError
from tenacity import retry, stop_after_attempt, wait_exponential

from app.schemas import Prop
from app.utils.cache import TTLCache


PRIZEPICKS_URL = os.getenv("PRIZEPICKS_URL", "https://partner-api.prizepicks.com/projections")
PRIZEPICKS_URL_FALLBACK = os.getenv("PRIZEPICKS_URL_FALLBACK", "https://api.prizepicks.com/projections")
NBA_LEAGUE_ID = os.getenv("PRIZEPICKS_NBA_LEAGUE_ID", "7")  # prizepicks league id for NBA
PER_PAGE = int(os.getenv("PRIZEPICKS_PER_PAGE", "250"))  # Reduced from 1000 - API might return duplicates with large page sizes
PRIZEPICKS_GAME_MODE = os.getenv("PRIZEPICKS_GAME_MODE", "pickem")


class PrizePicksClient:
    def __init__(self, refresh_seconds: int = 60):
        # Set cache TTL to 30 seconds to get fresher lines more frequently
        # PrizePicks updates lines frequently, so we refresh every 30 seconds to get current lines
        self.cache = TTLCache(ttl_seconds=30)
        self.session = requests.Session()
        ua = os.getenv(
            "PRIZEPICKS_UA",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        )
        cookie = os.getenv("PRIZEPICKS_COOKIE", "")
        self.session.headers.update(
            {
                "User-Agent": ua,
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "en-US,en;q=0.9",
                "Origin": "https://app.prizepicks.com",
                "Referer": "https://app.prizepicks.com/",
                "Accept-Encoding": "gzip, deflate, br",
                "X-Device-ID": "3b36c1c0-74c9-4f1b-9cb9-123456789abc",
            }
        )
        if cookie:
            self.session.headers.update({"Cookie": cookie})

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
    def _fetch_page(self, base_url: str, page: int) -> Dict:
        params = {
            "league_id": NBA_LEAGUE_ID,
            "per_page": PER_PAGE,
            "page": page,
            "game_mode": PRIZEPICKS_GAME_MODE,
        }
        resp = self.session.get(base_url, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def _url_candidates(self) -> Iterable[str]:
        env_urls = os.getenv("PRIZEPICKS_URLS", "")
        urls = [u.strip() for u in env_urls.split(",") if u.strip()]
        if not urls:
            urls = [PRIZEPICKS_URL, PRIZEPICKS_URL_FALLBACK]
        return urls

    def _build_player_map(self, included: List[Dict]) -> Dict[str, Dict]:
        player_map = {}
        for item in included:
            if item.get("type") == "new_player":
                player_map[item.get("id")] = item.get("attributes", {})
        return player_map
    
    def _build_game_map(self, included: List[Dict]) -> Dict[str, Dict]:
        game_map = {}
        for item in included:
            if item.get("type") == "game":
                game_id = item.get("id")
                game_attrs = item.get("attributes", {})
                game_map[game_id] = game_attrs
                # Debug: log first game to see structure
                if not hasattr(self, '_logged_game_structure'):
                    self._logged_game_structure = True
                    print(f"[DATA] Sample game structure - ID: {game_id}")
                    print(f"[DATA] Game attributes keys: {list(game_attrs.keys())}")
                    # Check for time-related fields
                    for key in game_attrs.keys():
                        if 'time' in key.lower() or 'start' in key.lower():
                            print(f"[DATA] Found time field '{key}': {game_attrs[key]}")
        return game_map

    def _parse_props(self, payload: Dict) -> List[Prop]:
        data = payload.get("data", [])
        included = payload.get("included", [])
        player_map = self._build_player_map(included)
        game_map = self._build_game_map(included)
        props: List[Prop] = []

        for item in data:
            attrs = item.get("attributes", {})
            relationships = item.get("relationships", {})
            player_rel = relationships.get("new_player", {}).get("data") or {}
            player_id = player_rel.get("id")
            
            # Handle combo props - they might not have a single player_id
            # Check if this is a combo prop by looking at the stat_type or description
            stat_type = attrs.get("stat_type") or attrs.get("stat") or "unknown"
            description = attrs.get("description") or attrs.get("name") or attrs.get("display_name") or ""
            
            # If no player_id, try to extract player name from description or other fields
            if not player_id:
                # Check if this might be a combo prop or if player info is elsewhere
                # For now, skip props without player_id but log them for debugging
                if not hasattr(self, '_skipped_no_player_count'):
                    self._skipped_no_player_count = 0
                if self._skipped_no_player_count < 5:
                    self._skipped_no_player_count += 1
                    print(f"[DATA] Skipping prop with no player_id: stat_type={stat_type}, description={description}")
                continue
            
            player_info = player_map.get(player_id, {})
            
            # Get game information - check multiple possible relationship keys
            game_rel = relationships.get("game", {}).get("data") or relationships.get("new_game", {}).get("data") or {}
            game_id = game_rel.get("id")
            game_info = game_map.get(game_id, {}) if game_id else {}
            
            # Also check if game info is in metadata
            if not game_info and game_id:
                # Try to find game in all included items, not just type "game"
                for item in included:
                    if item.get("id") == game_id:
                        game_info = item.get("attributes", {})
                        break
            
            league_id = attrs.get("league_id") or relationships.get("league", {}).get("data", {}).get("id")
            if str(league_id) != str(NBA_LEAGUE_ID):
                continue
            
            player_name_raw = player_info.get("display_name") or player_info.get("name") or "Unknown"
            
            # Filter out multi-player combo props (e.g., "Jaylen Brown + Stephen Curry")
            # These cannot be computed individually and user doesn't want them displayed
            if " + " in player_name_raw or " + " in description:
                # Skip combo props entirely - don't include them
                if not hasattr(self, '_skipped_combo_count'):
                    self._skipped_combo_count = 0
                if self._skipped_combo_count < 3:
                    self._skipped_combo_count += 1
                    print(f"[DATA] Filtering out multi-player combo prop: {player_name_raw} - {stat_type}")
                continue
            
            # Detect Demon and Goblin props - these can ONLY be "Over" (MORE) on PrizePicks
            # Demon/Goblin props are typically marked in the stat type or player name
            is_demon = "demon" in stat_type.lower() or "demon" in player_name_raw.lower()
            is_goblin = "goblin" in stat_type.lower() or "goblin" in player_name_raw.lower()
            is_promo_only_over = is_demon or is_goblin
            
            # NOTE: We NO LONGER filter out time-based props here
            # All props from PrizePicks will be included, even if we can't compute probabilities
            # Time-based props will be marked as non-computable in main.py processing
            
            # Check if this prop is active/available (PrizePicks might have inactive props)
            event_type = attrs.get("event_type", "").lower()
            # Skip inactive or invalid event types if they exist
            if event_type in ["inactive", "expired", "cancelled"]:
                continue
            
            # Try multiple possible field names for the line value
            # Priority: flash_sale_line_score (if exists) > line_score > others
            # #region agent log
            import json
            log_path = "/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log"
            try:
                with open(log_path, "a") as f:
                    f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"B","location":"prizepicks_client.py:170","message":"Line extraction - before","data":{"player":player_name_raw,"stat":stat_type,"flash_sale":attrs.get("flash_sale_line_score"),"line_score":attrs.get("line_score"),"line":attrs.get("line"),"all_line_fields":{"flash_sale_line_score":attrs.get("flash_sale_line_score"),"line_score":attrs.get("line_score"),"line":attrs.get("line"),"stat_line":attrs.get("stat_line"),"threshold":attrs.get("threshold"),"value":attrs.get("value")}},"timestamp":int(time.time()*1000)})+"\n")
            except: pass
            # #endregion
            line_val = (
                attrs.get("flash_sale_line_score") or  # Flash sale props might have different lines
                attrs.get("line_score") or 
                attrs.get("line") or 
                attrs.get("stat_line") or 
                attrs.get("threshold") or 
                attrs.get("value") or
                0.0
            )
            
            # Debug: log first few props to see what fields are available
            if not hasattr(self, '_line_debug_count'):
                self._line_debug_count = 0
            if self._line_debug_count < 5:
                self._line_debug_count += 1
                print(f"[DATA] Line extraction debug for {player_name_raw} - {stat_type}:")
                print(f"[DATA]   flash_sale_line_score={attrs.get('flash_sale_line_score')}, line_score={attrs.get('line_score')}")
                print(f"[DATA]   event_type={attrs.get('event_type')}, board_time={attrs.get('board_time')}")
                print(f"[DATA]   is_live={attrs.get('is_live')}, in_game={attrs.get('in_game')}, is_promo={attrs.get('is_promo')}")
                print(f"[DATA]   All attrs keys: {list(attrs.keys())[:20]}...")  # First 20 keys
            
            try:
                line_num = float(line_val)
            except Exception:
                line_num = 0.0
            # #region agent log
            try:
                with open(log_path, "a") as f:
                    f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"B","location":"prizepicks_client.py:193","message":"Line extraction - after","data":{"player":player_name_raw,"stat":stat_type,"line_val":line_val,"line_num":line_num},"timestamp":int(time.time()*1000)})+"\n")
            except: pass
            # #endregion
            
            # Skip props with invalid lines (0.0 or negative)
            if line_num <= 0:
                if self._line_debug_count <= 5:
                    print(f"[DATA] Skipping prop with invalid line: {player_name_raw} - {stat_type}, line_val={line_val}")
                continue
            
            # Get game start time from game info (this is the actual game start time)
            # PrizePicks uses "start_time" in game attributes, but check multiple possible field names
            game_start_time = (
                game_info.get("start_time") or 
                game_info.get("game_time") or 
                game_info.get("startTime") or
                attrs.get("start_time") or
                attrs.get("game_time")
            )
            
            # Debug: log what we found for first few props
            if not hasattr(self, '_time_debug_count'):
                self._time_debug_count = 0
            if self._time_debug_count < 3:
                self._time_debug_count += 1
                print(f"[DATA] Prop {self._time_debug_count}: player={player_name_raw}, game_id={game_id}, has_game_info={bool(game_info)}, start_time={game_start_time}")
            
            updated_at = attrs.get("updated_at") or attrs.get("created_at") or ""
            try:
                updated_ts = datetime.fromisoformat(updated_at.replace("Z", "+00:00")).timestamp()
            except Exception:
                updated_ts = 0.0
            # Set direction options based on prop type
            # Demon and Goblin props can ONLY be "Over" (MORE) on PrizePicks
            if is_promo_only_over:
                direction_options = ["MORE"]  # Only Over allowed
            else:
                direction_options = ["MORE", "LESS"]  # Both Over and Under allowed
            
            prop = Prop(
                playerId=str(player_id),
                playerName=player_name_raw,
                team=player_info.get("team"),
                opponent=attrs.get("description") or None,
                statType=stat_type,
                line=line_num,
                directionOptions=direction_options,
                gameTime=game_start_time,  # Use actual game start time
                payoutType=attrs.get("payout_type") or "standard",
                rawBoardSource={**item, "_updated_ts": updated_ts, "_is_demon": is_demon, "_is_goblin": is_goblin},
            )
            
            # Debug: log first few props to verify they match PrizePicks
            if not hasattr(self, '_prop_log_count'):
                self._prop_log_count = 0
            if self._prop_log_count < 10:
                self._prop_log_count += 1
                print(f"[DATA] Created prop #{self._prop_log_count}: {player_name_raw} - {stat_type} Line {line_num}")
            
            props.append(prop)
        return props

    def _fallback_props(self) -> List[Prop]:
        sample = {
            "playerId": "0",
            "playerName": "Sample Player",
            "team": "SMP",
            "opponent": "OPP",
            "statType": "points",
            "line": 20.5,
            "directionOptions": ["MORE", "LESS"],
            "gameTime": None,
            "payoutType": "standard",
            "rawBoardSource": {},
        }
        return [Prop(**sample)]

    def fetch_board(self, force_refresh: bool = True) -> List[Prop]:
        # ALWAYS force refresh to get the most current lines
        # PrizePicks updates lines frequently, so we always want fresh data
        self.cache.clear()
        print("[DATA] Fetching fresh props from PrizePicks (always fresh, no cache)")
        
        # Don't use cache - always fetch fresh to get current lines
        # cached = self.cache.get()
        # if cached is not None and not force_refresh:
        #     return cached

        all_props: List[Prop] = []
        errors = []
        try:
            for base in self._url_candidates():
                all_props.clear()
                page = 1
                max_pages = 50  # Increased limit to ensure we get all props (1050+ props might need more pages)
                try:
                    while page <= max_pages:
                        payload = self._fetch_page(base, page)
                        props = self._parse_props(payload)
                        all_props.extend(props)
                        meta = payload.get("meta", {})
                        total_pages = meta.get("total_pages") or meta.get("page_count") or 1
                        total_items = meta.get("total") or meta.get("total_count") or len(all_props)
                        print(f"[DATA] Fetched page {page}/{total_pages}: {len(props)} props (total so far: {len(all_props)}/{total_items})")
                        
                        # Validation: Check for duplicates within this page
                        prop_keys_this_page = {(p.playerId, p.statType, p.line) for p in props}
                        if len(prop_keys_this_page) < len(props):
                            duplicates = len(props) - len(prop_keys_this_page)
                            print(f"[DATA] WARNING: Found {duplicates} duplicate props on page {page} (same player+stat+line)")
                        
                        # Validation: Check if we're getting the same props as previous pages
                        if page > 1:
                            prev_page_keys = {(p.playerId, p.statType, p.line) for p in all_props[:-len(props)]}
                            this_page_keys = {(p.playerId, p.statType, p.line) for p in props}
                            overlap = prev_page_keys & this_page_keys
                            if overlap:
                                print(f"[DATA] WARNING: Page {page} contains {len(overlap)} props already seen on previous pages")
                        
                        if page >= total_pages:
                            print(f"[DATA] Reached last page ({total_pages}). Total props fetched: {len(all_props)}")
                            break
                        page += 1
                        time.sleep(0.05)
                    # success with this base url
                    print(f"[DATA] ✓ Successfully fetched {len(all_props)} total props from PrizePicks API")
                    break
                except HTTPError as e:
                    errors.append(f"{base}: {e}")
                    continue
        except HTTPError as e:
            if os.getenv("ALLOW_FAKE_BOARD", "false").lower() == "true":
                all_props = self._fallback_props()
            else:
                raise RuntimeError(f"PrizePicks fetch failed: {errors or e}") from e
        except Exception as e:
            if os.getenv("ALLOW_FAKE_BOARD", "false").lower() == "true":
                all_props = self._fallback_props()
            else:
                raise

        # Filter to only show CURRENT/ACTIVE PREGAME props
        # PrizePicks API returns ALL historical props, but we only want the CURRENT ones
        # Strategy: Keep ALL pregame props (not live/in-game) - be very lenient to ensure we get all props
        
        from datetime import timezone
        now = datetime.now(timezone.utc)
        now_ts = now.timestamp()
        
        # Filter props: Only filter out live/in-game props, keep ALL pregame props
        # Be VERY lenient - only exclude props that are explicitly live/in-game
        # Keep everything else to ensure we get all 1050+ props
        active_props: List[Prop] = []
        for p in all_props:
            attrs = p.rawBoardSource.get("attributes", {}) if isinstance(p.rawBoardSource, dict) else {}
            is_live = attrs.get("is_live", False)
            in_game = attrs.get("in_game", False)
            
            # USER REQUEST: Only show PREGAME props, filter out live/in-game
            if is_live or in_game:
                # Skip live/in-game props - user only wants pregame
                continue
            
            # Keep ALL other props - don't filter by time window
            # PrizePicks API already returns current props, so we trust it
            active_props.append(p)
        
        # Deduplicate: For each (playerId, statType, line), keep ONLY the MOST RECENT prop
        # CRITICAL: Keep ALL unique lines for each player/stat - don't remove multiple lines
        # PrizePicks shows multiple lines for the same player/stat (e.g., 36.0, 39.5, 44.5, 49.5)
        # We want to show ALL of them, not just one
        
        from datetime import timezone
        
        # Group by (playerId, statType, line) - keep most recent for each unique line
        # This deduplicates exact duplicates but keeps all unique lines
        # #region agent log
        import json
        log_path = "/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/app/.cursor/debug.log"
        try:
            with open(log_path, "a") as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"A","location":"prizepicks_client.py:353","message":"Deduplication - start","data":{"active_props_count":len(active_props)},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
        props_by_line: Dict[tuple, Prop] = {}
        for p in active_props:
            key = (p.playerId, p.statType, p.line)
            existing = props_by_line.get(key)
            
            if existing is None:
                props_by_line[key] = p
            else:
                # Keep the one with latest board_time or updated_at
                p_attrs = p.rawBoardSource.get("attributes", {}) if isinstance(p.rawBoardSource, dict) else {}
                existing_attrs = existing.rawBoardSource.get("attributes", {}) if isinstance(existing.rawBoardSource, dict) else {}
                
                p_board_time = p_attrs.get("board_time")
                existing_board_time = existing_attrs.get("board_time")
                
                should_replace = False
                if p_board_time and existing_board_time:
                    try:
                        p_bt = datetime.fromisoformat(p_board_time.replace("Z", "+00:00")).timestamp()
                        existing_bt = datetime.fromisoformat(existing_board_time.replace("Z", "+00:00")).timestamp()
                        if p_bt > existing_bt:
                            should_replace = True
                    except Exception:
                        pass
                elif p_board_time:
                    should_replace = True
                else:
                    # Fallback to updated_at
                    p_ts = p.rawBoardSource.get("_updated_ts", 0) if isinstance(p.rawBoardSource, dict) else 0
                    existing_ts = existing.rawBoardSource.get("_updated_ts", 0) if isinstance(existing.rawBoardSource, dict) else 0
                    if p_ts > existing_ts:
                        should_replace = True
                
                # #region agent log
                if "PRA" in p.statType or "pts+rebs+asts" in p.statType.lower():
                    try:
                        with open(log_path, "a") as f:
                            f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"A","location":"prizepicks_client.py:387","message":"Deduplication - conflict","data":{"player":p.playerName,"stat":p.statType,"line":p.line,"existing_line":existing.line,"p_board_time":p_board_time,"existing_board_time":existing_board_time,"should_replace":should_replace},"timestamp":int(time.time()*1000)})+"\n")
                    except: pass
                # #endregion
                if should_replace:
                    props_by_line[key] = p
        
        # CRITICAL: Keep ALL unique lines - don't deduplicate by (playerId, statType) only
        # This ensures we show all lines PrizePicks offers (e.g., multiple PRA lines for same player)
        final_props = list(props_by_line.values())
        
        # #region agent log
        try:
            with open(log_path, "a") as f:
                f.write(json.dumps({"sessionId":"debug-session","runId":"run1","hypothesisId":"A","location":"prizepicks_client.py:391","message":"Deduplication - complete","data":{"final_props_count":len(final_props),"props_by_line_count":len(props_by_line)},"timestamp":int(time.time()*1000)})+"\n")
        except: pass
        # #endregion
        
        # Debug: log filtering stats and verify we're getting the correct current lines
        # Validation: Check for duplicates before and after deduplication
        before_dedup_keys = {(p.playerId, p.statType, p.line) for p in active_props}
        after_dedup_keys = {(p.playerId, p.statType, p.line) for p in final_props}
        duplicates_removed = len(active_props) - len(final_props)
        
        print(f"[DATA] Filtered {len(all_props)} total props → {len(active_props)} active (pregame only) → {len(final_props)} unique (player+stat+line)")
        if duplicates_removed > 0:
            print(f"[DATA] Removed {duplicates_removed} duplicate props during deduplication")
        
        # Validation: Check prop distribution
        unique_players = len({p.playerId for p in final_props})
        unique_stats = len({p.statType for p in final_props})
        avg_props_per_player = len(final_props) / unique_players if unique_players > 0 else 0
        print(f"[DATA] Validation: {unique_players} unique players, {unique_stats} unique stat types, ~{avg_props_per_player:.1f} props per player")
        
        # Validation: Check if number seems reasonable
        if len(final_props) > 10000:
            print(f"[DATA] WARNING: {len(final_props)} props seems unusually high. PrizePicks typically has 500-2000 active props.")
        elif len(final_props) < 100:
            print(f"[DATA] WARNING: {len(final_props)} props seems unusually low. PrizePicks typically has 500-2000 active props.")
        
        # Log sample props to verify we're getting current lines
        # Check multiple players to ensure deduplication is working correctly
        sample_players = ["De'Aaron Fox", "Jaylen Brown", "Pascal Siakam", "Aaron Nesmith"]
        for player_name in sample_players:
            player_props = [p for p in final_props if player_name in p.playerName]
            if player_props:
                print(f"[DATA] {player_name} props ({len(player_props)} total):")
                for p in sorted(player_props, key=lambda x: x.statType)[:5]:  # Show first 5
                    attrs = p.rawBoardSource.get("attributes", {}) if isinstance(p.rawBoardSource, dict) else {}
                    board_time = attrs.get("board_time", "N/A")
                    is_live = attrs.get("is_live", False)
                    in_game = attrs.get("in_game", False)
                    print(f"[DATA]   - {p.statType} Line {p.line} (board_time={board_time}, is_live={is_live}, in_game={in_game})")
        
        # Debug: Log summary of fetched props and sample props for verification
        if not hasattr(self, '_logged_fetch_summary'):
            self._logged_fetch_summary = True
            print(f"[DATA] ✓ Fetched {len(final_props)} total props from PrizePicks")
            # Count by type
            combo_count = sum(1 for p in final_props if " + " in p.playerName)
            time_based_count = sum(1 for p in final_props if any(ind in p.statType.lower() for ind in ["1st 3", "quarter", "half", "qtr"]))
            print(f"[DATA]   - Combo props: {combo_count}")
            print(f"[DATA]   - Time-based props: {time_based_count}")
            print(f"[DATA]   - Regular props: {len(final_props) - combo_count - time_based_count}")
            
            # Show sample props for verification (especially Jaylen Brown since user mentioned it)
            jaylen_props = [p for p in final_props if "Jaylen Brown" in p.playerName]
            if jaylen_props:
                print(f"[DATA] Sample Jaylen Brown props ({len(jaylen_props)} total found):")
                # Show all Jaylen Brown props with their board_time to verify we're getting the right ones
                for p in sorted(jaylen_props, key=lambda x: x.statType)[:10]:
                    attrs = p.rawBoardSource.get("attributes", {}) if isinstance(p.rawBoardSource, dict) else {}
                    board_time = attrs.get("board_time", "N/A")
                    is_live = attrs.get("is_live", False)
                    print(f"[DATA]   - {p.statType} Line {p.line} (board_time={board_time}, is_live={is_live})")
            else:
                print(f"[DATA] WARNING: No Jaylen Brown props found in fetched props!")
            
            # Also show what we filtered out for Jaylen Brown to see if we're missing the right props
            jaylen_all = [p for p in all_props if "Jaylen Brown" in p.playerName and p.statType == "Pts+Rebs"]
            if len(jaylen_all) > 1:
                print(f"[DATA] DEBUG: Jaylen Brown Pts+Rebs had {len(jaylen_all)} props total:")
                for p in sorted(jaylen_all, key=lambda x: x.rawBoardSource.get("_updated_ts", 0) if isinstance(x.rawBoardSource, dict) else 0, reverse=True)[:5]:
                    attrs = p.rawBoardSource.get("attributes", {}) if isinstance(p.rawBoardSource, dict) else {}
                    board_time = attrs.get("board_time", "N/A")
                    is_live = attrs.get("is_live", False)
                    print(f"[DATA]     - Line {p.line} (board_time={board_time}, is_live={is_live})")
            
            # Also show a sample of other popular players to verify we're getting the right props
            popular_players = ["DeMar DeRozan", "Derrick White", "Payton Pritchard"]
            for player_name in popular_players:
                player_props = [p for p in final_props if player_name in p.playerName]
                if player_props:
                    print(f"[DATA] Sample {player_name} props ({len(player_props)} found):")
                    for p in sorted(player_props, key=lambda x: (x.statType, x.line))[:5]:
                        print(f"[DATA]   - {p.statType} Line {p.line}")
        
        self.cache.set(final_props)
        return final_props

