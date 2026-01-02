# How to Restart the Service

## Quick Restart Commands

**Restart the service:**
```bash
launchctl unload ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist
launchctl load ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist
```

**Or use this one-liner:**
```bash
launchctl unload ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist && launchctl load ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist
```

## Check Status

**Check if service is running:**
```bash
launchctl list | grep nba-prop-evaluator
```

**View live logs:**
```bash
tail -f ~/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/server.log
```

**View error logs:**
```bash
tail -f ~/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/server.error.log
```

## Stop the Service

**Stop the service:**
```bash
launchctl unload ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist
```

## Start the Service

**Start the service:**
```bash
launchctl load ~/Library/LaunchAgents/com.ryanqazwsx.nba-prop-evaluator.plist
```

## Access the Website

Once running, open your browser to:
**http://localhost:8000**

