# How to Find and Edit Your .env File 📁

## Quick Way to Find It

### Option 1: Using Terminal
```bash
cd /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
open .env
```

This will open the `.env` file in your default text editor.

### Option 2: Using Finder (Mac)
1. Open **Finder**
2. Press `Cmd + Shift + G` (Go to Folder)
3. Paste this path:
   ```
   /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
   ```
4. Press Enter
5. Look for a file named `.env` (it might be hidden - press `Cmd + Shift + .` to show hidden files)

### Option 3: Using VS Code / Cursor
1. Open the project folder in Cursor/VS Code
2. Look in the file explorer on the left
3. The `.env` file should be at the root level (same level as `app/`, `requirements.txt`)

---

## If the File Doesn't Exist

Create it:

**Terminal:**
```bash
cd /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
touch .env
open .env
```

**Or in Cursor/VS Code:**
1. Right-click in the file explorer
2. New File
3. Name it `.env`
4. Add your keys

---

## Full Path

The file should be at:
```
/Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator/.env
```

---

## What to Put in It

```bash
API_SPORTS_KEY=your_key_here
ODDS_API_KEY=your_key_here
```

---

*Once you find it, you can edit it with any text editor!*

