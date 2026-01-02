#!/bin/bash

# Script to install NBA Prop Evaluator as a macOS launchd service
# This will make it start automatically when you log in

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PLIST_FILE="$SCRIPT_DIR/com.ryanqazwsx.nba-prop-evaluator.plist"
LAUNCHD_DIR="$HOME/Library/LaunchAgents"

echo "Installing NBA Prop Evaluator as a background service..."
echo ""

# Make start script executable
chmod +x "$SCRIPT_DIR/start_server.sh"

# Copy plist to LaunchAgents directory
mkdir -p "$LAUNCHD_DIR"
cp "$PLIST_FILE" "$LAUNCHD_DIR/"

# Load the service
launchctl load "$LAUNCHD_DIR/com.ryanqazwsx.nba-prop-evaluator.plist"

echo "✅ Service installed successfully!"
echo ""
echo "The server will now:"
echo "  - Start automatically when you log in"
echo "  - Restart automatically if it crashes"
echo "  - Run in the background"
echo ""
echo "To check if it's running:"
echo "  launchctl list | grep nba-prop-evaluator"
echo ""
echo "To stop the service:"
echo "  launchctl unload ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist"
echo ""
echo "To start it manually:"
echo "  launchctl load ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist"
echo ""
echo "To view logs:"
echo "  tail -f $SCRIPT_DIR/server.log"
echo ""
echo "The website will be available at: http://localhost:8000"

