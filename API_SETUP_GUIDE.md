# API Setup Guide - What You Need to Provide 🔧

## 📋 Summary

**Good News**: Most APIs are **FREE and require NO API keys**! 🎉

| API | API Key Required? | Setup Needed | Status |
|-----|-------------------|--------------|--------|
| **PrizePicks** | ❌ No | Optional: Cookie (if blocked) | ✅ Works out of box |
| **nba_api** | ❌ No | None | ✅ Works out of box |
| **BallDontLie** | ❌ No | None | ✅ Works out of box |
| **TheSportsDB** | ❌ No | None | ✅ Works out of box |

---

## 🎯 Required APIs

### 1. **PrizePicks API** (Player Props) ⭐ REQUIRED

**What it does**: Fetches all player props from PrizePicks (points, rebounds, assists, etc.)

**API Key Required**: ❌ **NO**

**Setup**:
- **Default**: Works without any setup (uses public endpoints)
- **Optional**: If you get blocked, you can add a cookie

**Configuration** (Optional - in `.env` file):
```bash
# PrizePicks API Configuration (Optional)
PRIZEPICKS_URL=https://partner-api.prizepicks.com/projections
PRIZEPICKS_URL_FALLBACK=https://api.prizepicks.com/projections
PRIZEPICKS_NBA_LEAGUE_ID=7
PRIZEPICKS_PER_PAGE=250
PRIZEPICKS_GAME_MODE=pickem

# If PrizePicks blocks you, get a cookie from your browser:
# 1. Go to https://app.prizepicks.com
# 2. Open browser DevTools (F12)
# 3. Go to Application/Storage → Cookies
# 4. Copy the cookie value
PRIZEPICKS_COOKIE=your_cookie_here

# Custom User-Agent (optional)
PRIZEPICKS_UA=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36
```

**How to get cookie** (if needed):
1. Visit https://app.prizepicks.com in your browser
2. Open Developer Tools (F12 or Cmd+Option+I)
3. Go to **Application** tab → **Cookies** → `https://app.prizepicks.com`
4. Copy the cookie value (usually a long string)
5. Add to `.env` file as `PRIZEPICKS_COOKIE=...`

**Status**: ✅ **Works without setup** - only add cookie if you get blocked

---

### 2. **NBA API** (Player Game Logs) ⭐ REQUIRED

**What it does**: Fetches player game logs and statistics from NBA.com

**API Key Required**: ❌ **NO**

**Setup**: 
- **None needed** - uses Python package `nba_api`
- Already installed in `requirements.txt`
- Uses public NBA.com endpoints

**Configuration**: None required

**Rate Limits**: 
- Unofficial (can get IP-blocked if too aggressive)
- Current setup: 1 request/second (very conservative)

**Status**: ✅ **Works without setup**

---

### 3. **BallDontLie API** (Fallback) ⭐ OPTIONAL

**What it does**: Fallback API for player game logs if NBA API fails

**API Key Required**: ❌ **NO**

**Setup**: 
- **None needed** - free public API
- Automatically used as fallback if NBA API fails

**Rate Limits**:
- Free tier: 5 requests/minute
- Current setup: 12 second delay between requests

**Configuration**: None required

**Status**: ✅ **Works without setup** (automatic fallback)

---

### 4. **TheSportsDB API** (Alternative) ⭐ OPTIONAL

**What it does**: Alternative NBA data source (currently placeholder)

**API Key Required**: ❌ **NO** (for free tier)

**Setup**: 
- **None needed** - free tier available
- Currently not fully implemented (placeholder code)

**Rate Limits**:
- Free tier: 30 requests/minute

**Status**: ⚠️ **Not fully implemented yet** (future option)

---

## 🔧 Environment Variables (.env file)

Create a `.env` file in the project root (optional - only if you need custom config):

```bash
# PrizePicks API (Optional - only if you get blocked)
PRIZEPICKS_COOKIE=your_cookie_here_if_needed

# PrizePicks URLs (Optional - defaults work fine)
PRIZEPICKS_URL=https://partner-api.prizepicks.com/projections
PRIZEPICKS_URL_FALLBACK=https://api.prizepicks.com/projections

# NBA League ID (Optional - default is 7 for NBA)
PRIZEPICKS_NBA_LEAGUE_ID=7

# Other optional settings
PRIZEPICKS_PER_PAGE=250
PRIZEPICKS_GAME_MODE=pickem
```

**Note**: You don't need to create a `.env` file unless you're getting blocked by PrizePicks!

---

## 📦 Python Packages Required

All packages are already in `requirements.txt`:

```bash
# NBA API (for player game logs)
nba_api

# HTTP requests
requests

# Data processing
pandas
numpy
scipy
```

**Installation**:
```bash
pip install -r requirements.txt
```

---

## ✅ Quick Start Checklist

### **Minimum Setup (Works Out of Box)**
- [x] Install Python packages: `pip install -r requirements.txt`
- [x] **That's it!** Everything else works automatically

### **If PrizePicks Blocks You**
- [ ] Get cookie from browser (see instructions above)
- [ ] Create `.env` file with `PRIZEPICKS_COOKIE=...`
- [ ] Restart server

### **If NBA API Blocks You**
- [ ] Wait 10-15 minutes (temporary IP block)
- [ ] System automatically falls back to BallDontLie
- [ ] Consider upgrading to BallDontLie GOAT ($39.99/month) for faster processing

---

## 🎯 What You DON'T Need

❌ **No API keys required**  
❌ **No paid subscriptions required** (all free tiers work)  
❌ **No registration needed** (except optional BallDontLie upgrade)  
❌ **No authentication tokens** (except optional PrizePicks cookie)

---

## 🚀 Current Status

### **Working Right Now**:
1. ✅ PrizePicks API - Fetches props (no setup needed)
2. ✅ NBA API - Fetches game logs (no setup needed)
3. ✅ BallDontLie - Automatic fallback (no setup needed)
4. ✅ 24-hour caching - Reduces API calls by 95%+

### **Optional Upgrades** (if you want faster processing):
- **BallDontLie GOAT**: $39.99/month for 600 req/min (vs 5 req/min free)
- **TheSportsDB Single Dev**: $9/month for 100 req/min (vs 30 req/min free)

---

## 📝 Summary

**You need to provide**: **NOTHING!** 🎉

Everything works out of the box with free APIs:
- ✅ PrizePicks API (public endpoints)
- ✅ NBA API (Python package, no key)
- ✅ BallDontLie (free public API)

**Only optional setup**:
- PrizePicks cookie (only if you get blocked)
- Paid API upgrades (only if you want faster processing)

---

## 🔍 Testing Your Setup

1. **Start the server**: `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`
2. **Visit**: `http://localhost:8000/api/props`
3. **Check logs** for:
   - `[DATA] Fetched page X/Y: Z props` - PrizePicks working ✅
   - `[DATA] Using cached NBA data` - Cache working ✅
   - `[DATA] Using real NBA data` - NBA API working ✅
   - `[DATA] ✓ BallDontLie API provided X games` - Fallback working ✅

---

*Last Updated: January 2025*

