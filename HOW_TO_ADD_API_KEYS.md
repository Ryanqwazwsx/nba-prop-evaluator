# How to Add Your API Keys 🔑

## Quick Steps

### 1. Create `.env` File

In the **project root** (same folder as `app/` and `requirements.txt`):

```bash
cd /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
```

Create a file named `.env` (with a dot at the beginning):

```bash
touch .env
```

Or copy the example:
```bash
cp .env.example .env
```

### 2. Edit `.env` File

Open `.env` in any text editor and add your keys:

```bash
# API-Sports API Key
API_SPORTS_KEY=your_actual_api_sports_key_here

# The Odds API Key  
ODDS_API_KEY=your_actual_odds_api_key_here
```

**Replace:**
- `your_actual_api_sports_key_here` → Your API-Sports key
- `your_actual_odds_api_key_here` → Your Odds API key

### 3. Save and Restart

1. **Save the `.env` file**
2. **Restart the server** (if it's running):
   ```bash
   # Stop the server (Ctrl+C)
   # Then start again:
   ./start-server.sh
   ```

---

## Where to Get Your Keys

### API-Sports Key
1. Go to: https://rapidapi.com/api-sports/api/api-nba
2. Sign up for **PRO plan** ($15/month)
3. Go to Dashboard → Copy your API key
4. Paste it in `.env` as `API_SPORTS_KEY=...`

### The Odds API Key
1. Go to: https://the-odds-api.com/
2. Sign up (FREE tier: 500 credits/month, or $30/month for 20K)
3. Go to Dashboard → Copy your API key
4. Paste it in `.env` as `ODDS_API_KEY=...`

---

## File Location

Your `.env` file should be here:
```
nba-prop-evaluator/
├── .env              ← PUT YOUR KEYS HERE
├── app/
├── requirements.txt
├── README.md
└── ...
```

**Important:** The `.env` file must be in the **root** of the project (same level as `app/` folder).

---

## Verify It's Working

After adding keys and restarting, you should see:

```
[API] Using The Odds API for player props
[API] Using API-Sports for player/team stats
```

If you see warnings like:
```
[WARNING] API_SPORTS_KEY not set
[WARNING] ODDS_API_KEY not set
```

Then:
- Check `.env` file exists
- Check keys are correct (no extra spaces)
- Restart the server

---

## Example `.env` File

```bash
API_SPORTS_KEY=abc123def456ghi789jkl012mno345pqr678stu901vwx234yz
ODDS_API_KEY=xyz987wvu654tsr321qpo098nml765kji432hgf109edc876ba
```

**Note:** 
- No quotes needed around the keys
- No spaces around the `=` sign
- One key per line

---

## For Deployment (Railway/Render/etc.)

When deploying online, add these as **Environment Variables** in your hosting platform:

1. **Railway**: Project → Variables → Add Variable
2. **Render**: Environment → Add Environment Variable
3. **Fly.io**: `fly secrets set API_SPORTS_KEY=xxx ODDS_API_KEY=xxx`

**Don't commit `.env` to GitHub!** It's already in `.gitignore`.

---

*That's it! Just create `.env` file and add your keys!* ✅

