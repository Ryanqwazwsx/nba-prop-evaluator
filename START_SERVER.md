# 🚀 Quick Start Guide

## Step 1: Install Packages in Virtual Environment

You installed packages to your system Python, but the app uses a virtual environment. Run:

```bash
# Activate the virtual environment
source .venv/bin/activate

# Install all dependencies
pip install -r requirements.txt

# Verify installation
python -c "import numpy; import pandas; import fastapi; print('✅ All packages installed!')"
```

## Step 2: Start the Backend Server

```bash
# Make sure you're in the project directory
cd ~/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator

# Activate venv (if not already activated)
source .venv/bin/activate

# Start the server
./start_server.sh
```

**OR** if `start_server.sh` doesn't work:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Step 3: Start the Frontend (Optional - in a new terminal)

```bash
cd frontend
npm install
npm run dev
```

## ✅ What to Expect

1. **Backend starts** at `http://0.0.0.0:8000`
2. **API docs** available at `http://localhost:8000/api/docs`
3. **Frontend** (if started) at `http://localhost:3000`

## ⚠️ Common Issues

### "ModuleNotFoundError"
- Make sure you activated the venv: `source .venv/bin/activate`
- Reinstall packages: `pip install -r requirements.txt`

### "Permission denied" on scripts
```bash
chmod +x start_server.sh verify_and_start.sh
```

### Database warnings
- **This is OK!** The app works without PostgreSQL
- It will use in-memory caching instead

## 🎯 You're Ready!

Once the backend is running, you can:
- Access API docs: http://localhost:8000/api/docs
- Test the API: `curl http://localhost:8000/api/health`
- Use the frontend (if started): http://localhost:3000
