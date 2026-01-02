# Setup API Keys - Quick Start Guide 🚀

## Required API Keys

You need **2 API keys** to run the application:

1. **API-Sports API Key** - For player stats, team stats, player lookup
2. **The Odds API Key** - For player props

---

## Step 1: Get Your API Keys

### API-Sports (Required)
1. Go to: https://rapidapi.com/api-sports/api/api-nba
2. Sign up for **PRO plan** ($15/month)
3. Get your API key from the dashboard
4. Copy the key (starts with something like `abc123...`)

### The Odds API (Required)
1. Go to: https://the-odds-api.com/
2. Sign up (FREE tier: 500 credits/month, or $30/month for 20K credits)
3. Get your API key from the dashboard
4. Copy the key

---

## Step 2: Create .env File

1. Copy the example file:
   ```bash
   cp .env.example .env
   ```

2. Open `.env` and add your keys:
   ```bash
   # API-Sports API Key
   API_SPORTS_KEY=your_api_sports_key_here
   
   # The Odds API Key
   ODDS_API_KEY=your_odds_api_key_here
   ```

3. Replace `your_api_sports_key_here` and `your_odds_api_key_here` with your actual keys

---

## Step 3: Verify Setup

Run the application:
```bash
source .venv/bin/activate
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
[API] Using The Odds API for player props
[API] Using API-Sports for player/team stats
```

If you see warnings about missing keys, check your `.env` file.

---

## Fallback Behavior

If you don't set the API keys:
- **Props**: Falls back to PrizePicks API (free, but may be rate-limited)
- **Stats**: Falls back to NBA API (free, but rate-limited)

**Recommendation**: Always use the paid APIs for better reliability and higher rate limits.

---

## Troubleshooting

### "API_SPORTS_KEY not set"
- Check your `.env` file exists
- Verify the key is correct (no extra spaces)
- Restart the server after adding the key

### "ODDS_API_KEY not set"
- Same as above

### API calls failing
- Check your API key is valid
- Verify you have credits/quota remaining
- Check API status pages

---

*Last Updated: January 2025*

