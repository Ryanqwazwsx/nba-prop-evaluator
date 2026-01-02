# Complete API Setup Guide 🎯

## Quick Start

**You only need 2 API keys to run the entire application:**

1. **API-Sports API Key** - For player stats, team stats, player lookup
2. **The Odds API Key** - For player props

---

## Step 1: Get API Keys

### 1. API-Sports (Required)
- **URL**: https://rapidapi.com/api-sports/api/api-nba
- **Plan**: PRO ($15/month) - 300 requests/day
- **Get Key**: Sign up → Dashboard → Copy API key

### 2. The Odds API (Required)
- **URL**: https://the-odds-api.com/
- **Plan**: FREE (500 credits/month) or $30/month (20K credits)
- **Get Key**: Sign up → Dashboard → Copy API key

---

## Step 2: Configure Environment

1. **Create `.env` file** in the project root:
   ```bash
   cd /path/to/nba-prop-evaluator
   cp .env.example .env
   ```

2. **Edit `.env` and add your keys**:
   ```bash
   API_SPORTS_KEY=your_actual_api_sports_key_here
   ODDS_API_KEY=your_actual_odds_api_key_here
   ```

3. **Save the file**

---

## Step 3: Run the Application

```bash
# Activate virtual environment
source .venv/bin/activate

# Start the server
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
[API] Using The Odds API for player props
[API] Using API-Sports for player/team stats
```

---

## What Each API Does

### API-Sports
- ✅ Player game logs (last 20 games)
- ✅ Team defensive statistics
- ✅ Player lookup (name → ID)
- ✅ Replaces NBA API (which is rate-limited)

### The Odds API
- ✅ Player props (Points, Rebounds, Assists, etc.)
- ✅ Betting lines
- ✅ Replaces PrizePicks API (which may be rate-limited)

---

## Fallback Behavior

If you don't set the API keys, the app will:
- **Props**: Use PrizePicks API (free, but rate-limited)
- **Stats**: Use NBA API (free, but rate-limited)

**Recommendation**: Always use the paid APIs for better reliability.

---

## Troubleshooting

### "API_SPORTS_KEY not set"
- Check `.env` file exists in project root
- Verify key has no extra spaces
- Restart server after adding key

### "ODDS_API_KEY not set"
- Same as above

### API calls failing
- Verify API keys are correct
- Check you have credits/quota remaining
- Check API status pages

### Still using old APIs
- Make sure `.env` file is in the project root (same directory as `app/`)
- Restart the server after adding keys
- Check console output for which APIs are being used

---

## Cost Summary

**Minimum Required:**
- API-Sports PRO: $15/month
- The Odds API: FREE (500 credits/month) or $30/month (20K credits)
- **Total: $15-45/month**

---

## Next Steps

1. ✅ Get both API keys
2. ✅ Create `.env` file with keys
3. ✅ Start the server
4. ✅ Verify APIs are working (check console output)
5. ✅ Open http://localhost:8000 in your browser

---

*Everything is ready! Just add your API keys and you're good to go.* 🚀

