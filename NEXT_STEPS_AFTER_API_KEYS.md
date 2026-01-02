# Next Steps After Adding API Keys ✅

## 1. Restart the Server

If your server is running, you need to restart it to load the new API keys:

**Stop the server:**
- Press `Ctrl + C` in the terminal where the server is running

**Start the server again:**
```bash
cd /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
./start-server.sh
```

Or manually:
```bash
source .venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## 2. Verify API Keys Are Loaded

When the server starts, you should see:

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
- Check your `.env` file has the keys
- Make sure there are no extra spaces
- Restart the server

---

## 3. Test the Application

1. **Open your browser**
2. **Go to:** http://localhost:8000
3. **You should see:**
   - The NBA Props interface
   - Props loading with calculations
   - Win percentages and EV values

---

## 4. Check for Errors

Watch the terminal output for:
- ✅ `[API] Using The Odds API for player props` - Good!
- ✅ `[API] Using API-Sports for player/team stats` - Good!
- ❌ Any error messages about API keys - Check your keys
- ❌ Rate limit errors - Normal, means keys are working but you hit limits

---

## 5. If Something's Not Working

### Keys not being read?
- Make sure `.env` file is in the project root (same folder as `app/`)
- Check for typos: `API_SPORTS_KEY` and `ODDS_API_KEY` (exact spelling)
- No quotes around the keys
- Restart the server

### API errors?
- Verify your API keys are correct
- Check you have credits/quota remaining
- Check API status pages

---

## You're All Set! 🎉

Once you see the success messages and the website loads, you're good to go!

---

*Next: Open http://localhost:8000 and start using your NBA prop evaluator!*

