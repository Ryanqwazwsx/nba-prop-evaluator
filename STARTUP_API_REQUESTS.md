# API Requests on Website Startup 📊

## Startup Flow Analysis

When you visit the website and `/api/props` is called, here's what happens:

### 1. **PrizePicks API Calls** (Not NBA API)
- **Calls**: ~1-5 requests (pagination)
- **Purpose**: Fetch all props from PrizePicks
- **Rate**: Not rate-limited (PrizePicks API)
- **Result**: ~7,000 props (filtered to ~2,000-3,000 after category filtering)

### 2. **Player Lookup** (No API Calls)
- **Calls**: 0 API calls
- **Purpose**: Find NBA player IDs for each unique player name
- **Method**: Local lookup in `nba_api.stats.static.players` (cached in memory)
- **Result**: ~200-300 unique players

### 3. **Game Log Fetching** (NBA API Calls) ⚠️
This is where the NBA API calls happen:

#### **First Startup (No Cache)**
- **Unique Players**: ~200-300 players
- **API Calls per Player**: 1-2 calls (current season + fallback to previous season)
- **Total API Calls**: **200-600 calls** (worst case)
- **With Rate Limiting**: 1 call/second = **3-10 minutes** to fetch all

#### **Subsequent Startups (With Cache)**
- **Cached Players**: Most players (if cache is <24 hours old)
- **API Calls**: **0-50 calls** (only for new players or expired cache)
- **Time**: **<1 minute** (most from cache)

### 4. **BallDontLie Fallback** (If NBA API Fails)
- **Calls**: 1-2 per player (player search + game stats)
- **Rate**: 5 req/min (free tier) = 12 seconds between calls
- **Time**: **40-60 minutes** for 200 players (if all fail)

---

## Detailed Breakdown

### Scenario 1: **Cold Start (No Cache)**
```
PrizePicks API:     1-5 calls    (instant)
Player Lookup:      0 calls      (instant, local)
NBA API:            200-300 calls (3-10 minutes @ 1 req/sec)
BallDontLie:        0 calls      (not needed if NBA works)

TOTAL:              201-305 calls
TIME:               ~3-10 minutes
```

### Scenario 2: **Warm Start (24-Hour Cache)**
```
PrizePicks API:     1-5 calls    (instant)
Player Lookup:      0 calls      (instant, local)
NBA API:            0-50 calls   (only new/expired players)
BallDontLie:        0 calls      (not needed)

TOTAL:              1-55 calls
TIME:               ~1-2 minutes
```

### Scenario 3: **NBA API Blocked (All Fail)**
```
PrizePicks API:     1-5 calls    (instant)
Player Lookup:      0 calls      (instant, local)
NBA API:            200-300 calls (all fail)
BallDontLie:        200-600 calls (player search + stats)
                    40-60 minutes @ 5 req/min

TOTAL:              401-905 calls
TIME:               ~40-60 minutes
```

---

## Current Configuration

### Rate Limiting
- **NBA API**: 1 concurrent request, 1 second delay = **1 req/sec max**
- **BallDontLie**: 1 concurrent request, 12 second delay = **5 req/min max**

### Caching
- **Cache TTL**: 24 hours (86400 seconds)
- **Persistent Cache**: Saves to disk, survives restarts
- **Cache Invalidation**: Smart (only invalidates if new games played)

---

## Optimization Impact

### Before Caching (1 hour TTL)
- **Daily Calls**: ~200-300 calls/day
- **Per Startup**: 200-300 calls (if cache expired)

### After Caching (24 hour TTL)
- **Daily Calls**: ~200-300 calls/day (first time only)
- **Per Startup**: 0-50 calls (95%+ cache hit rate)

**Reduction**: **95%+ fewer API calls** 🎉

---

## Recommendations

### For Your Use Case (~200-300 unique players):

1. **First Startup**: 
   - Expect **200-300 NBA API calls**
   - Takes **3-10 minutes** (with current rate limiting)
   - Cache everything for 24 hours

2. **Subsequent Startups** (within 24 hours):
   - Expect **0-50 API calls** (only new/expired players)
   - Takes **<1 minute** (most from cache)

3. **If NBA API is Blocked**:
   - Falls back to BallDontLie
   - Takes **40-60 minutes** (5 req/min limit)
   - Consider upgrading to BallDontLie GOAT ($39.99) for 600 req/min

### Free Tier Limits Check:

| API | Free Limit | Your Usage | Status |
|-----|------------|------------|--------|
| **nba_api** | Unofficial | 200-300/day | ✅ Should work |
| **BallDontLie** | 5 req/min | 200-600 calls | ⚠️ Takes 40-60 min |
| **TheSportsDB** | 30 req/min | 200-300 calls | ✅ Takes 7-10 min |

**Recommendation**: With 24-hour caching, you should stay well within free tier limits!

---

## Monitoring

Check your logs for:
- `[API] Found X unique players` - Shows how many players need data
- `[API] Pre-fetched game logs for X/Y players` - Shows cache hit rate
- `[DATA] Using cached NBA data` - Cache hits (no API call)
- `[DATA] Using real NBA data` - Cache miss (API call made)

---

*Last Updated: January 2025*

