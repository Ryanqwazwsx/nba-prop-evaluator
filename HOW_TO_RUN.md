# How to Run the Application 🚀

## Quick Start (Easiest Way)

### Option 1: Use the Start Script
```bash
cd /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
./start-server.sh
```

That's it! The server will start automatically.

---

## Option 2: Manual Start

### Step 1: Open Terminal
Open Terminal on your Mac.

### Step 2: Navigate to Project
```bash
cd /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
```

### Step 3: Activate Virtual Environment
```bash
source .venv/bin/activate
```

### Step 4: Start the Server
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## What You Should See

When the server starts, you'll see output like:

```
INFO:     Started server process
INFO:     Waiting for application startup.
[APP] Database initialized successfully
[API] Using The Odds API for player props
[API] Using API-Sports for player/team stats
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

---

## Access the Website

Once the server is running:

1. **Open your web browser**
2. **Go to:** http://localhost:8000
3. **You should see:** The NBA Props interface with calculations!

---

## Stop the Server

When you want to stop the server:
- Press `Ctrl + C` in the terminal

---

## Troubleshooting

### "Command not found: python"
```bash
# Use python3 instead:
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### "Port 8000 already in use"
```bash
# Kill the process using port 8000:
lsof -ti:8000 | xargs kill -9

# Then start again
```

### "Module not found"
```bash
# Make sure virtual environment is activated:
source .venv/bin/activate

# If still not working, reinstall dependencies:
pip install -r requirements.txt
```

---

## Quick Reference

**Start:**
```bash
./start-server.sh
```

**Stop:**
```
Ctrl + C
```

**Access:**
```
http://localhost:8000
```

---

*That's it! Just run `./start-server.sh` and open http://localhost:8000 in your browser!*

