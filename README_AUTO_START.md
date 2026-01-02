# Auto-Start Setup for NBA Prop Evaluator

This guide will help you set up the NBA Prop Evaluator to run automatically like a regular app, without needing to use the terminal.

## Option 1: Background Service (Recommended - Runs Automatically on Login)

This will make the server start automatically when you log in and run in the background.

### Installation:

1. Open Terminal
2. Navigate to the project directory:
   ```bash
   cd ~/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
   ```

3. Run the install script:
   ```bash
   chmod +x install_service.sh
   ./install_service.sh
   ```

That's it! The server will now:
- ✅ Start automatically when you log in
- ✅ Restart automatically if it crashes
- ✅ Run in the background (no terminal window needed)

### Managing the Service:

**Check if it's running:**
```bash
launchctl list | grep nba-prop-evaluator
```

**Stop the service:**
```bash
launchctl unload ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist
```

**Start the service:**
```bash
launchctl load ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist
```

**View logs:**
```bash
tail -f server.log
```

**Uninstall the service:**
```bash
chmod +x uninstall_service.sh
./uninstall_service.sh
```

## Option 2: Double-Click App (Manual Start)

If you prefer to start it manually by double-clicking, you can create a macOS app:

1. Open **Automator** (Applications > Automator)
2. Choose **Application**
3. Add a **Run Shell Script** action
4. Paste this script:
   ```bash
   cd ~/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
   source .venv/bin/activate
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
5. Save as "NBA Prop Evaluator" in your Applications folder
6. Double-click to start the server

## Accessing the Website

Once the server is running (either way), open your browser and go to:

**http://localhost:8000**

The server will automatically:
- Fetch props from PrizePicks every 60 seconds
- Update injury data every hour
- Process all props with real NBA data

## Troubleshooting

**If the service doesn't start:**
- Check the logs: `tail -f server.log`
- Make sure Python 3.11 is installed: `python3.11 --version`
- Make sure the virtual environment exists: `ls .venv/bin/python`

**If you see port 8000 already in use:**
- Kill the existing process: `lsof -ti:8000 | xargs kill`
- Or change the port in `start_server.sh` to 8001

