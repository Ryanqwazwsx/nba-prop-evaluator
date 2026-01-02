#!/bin/bash

# Script to uninstall the NBA Prop Evaluator service

LAUNCHD_DIR="$HOME/Library/LaunchAgents"
PLIST_FILE="$LAUNCHD_DIR/com.ryanqazwsx.nba-prop-evaluator.plist"

echo "Uninstalling NBA Prop Evaluator service..."
echo ""

# Unload the service if it's running
if [ -f "$PLIST_FILE" ]; then
    launchctl unload "$PLIST_FILE" 2>/dev/null
    rm "$PLIST_FILE"
    echo "✅ Service uninstalled successfully!"
else
    echo "Service not found. It may already be uninstalled."
fi

