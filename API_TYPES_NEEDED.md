# API Types You Need - By Category 📋

## 🎯 API Types Required

You need **4 types of APIs**:

### 1. **Player Props API** 🎲
**What it does**: Gets betting lines/props for players
- Player names
- Stat types (Points, Rebounds, Assists, etc.)
- Betting lines (25.5, 8.5, etc.)
- Over/Under options

**Current Implementation**: PrizePicks API
**Alternative Options**: Any sportsbook API that provides player props

---

### 2. **Player Statistics API** 📊
**What it does**: Gets player game logs and performance data
- Last 20 games statistics
- Points, rebounds, assists per game
- Historical performance
- Recent form trends

**Current Implementation**: NBA API (primary) / BallDontLie (fallback)
**Alternative Options**: Any API that provides player game logs

---

### 3. **Team Statistics API** 🏀
**What it does**: Gets team/opponent defensive metrics
- Defensive rating
- Pace (possessions per game)
- Team defensive stats
- Opponent strength metrics

**Current Implementation**: NBA API
**Alternative Options**: Any API that provides team defensive statistics

---

### 4. **Player Lookup API** 🔍
**What it does**: Converts player names to player IDs
- Player name → Player ID mapping
- Team affiliations
- Player metadata

**Current Implementation**: NBA API (static data)
**Alternative Options**: Any API that provides player name/ID mapping

---

## 📊 Summary Table

| API Type | Purpose | Current Provider | Can Replace With |
|----------|---------|------------------|------------------|
| **Player Props API** | Get betting lines | PrizePicks | Any sportsbook API |
| **Player Statistics API** | Get game logs | NBA API / BallDontLie | Any stats API |
| **Team Statistics API** | Get opponent data | NBA API | Any team stats API |
| **Player Lookup API** | Name → ID mapping | NBA API | Any player database API |

---

## 🔄 What Each API Type Provides

### **1. Player Props API** → "What can I bet on?"
```
Input: None
Output: 
- List of all available props
- Player names
- Stat types (Points, Rebounds, etc.)
- Betting lines (25.5, 8.5, etc.)
```

### **2. Player Statistics API** → "How has this player been performing?"
```
Input: Player ID
Output:
- Last 20 games
- Points per game: [28, 25, 30, ...]
- Rebounds per game: [8, 10, 7, ...]
- Assists per game: [10, 8, 12, ...]
```

### **3. Team Statistics API** → "How tough is the opponent?"
```
Input: Team ID
Output:
- Defensive rating: 108.5
- Pace: 98.2
- Points allowed per game: 105.3
```

### **4. Player Lookup API** → "What's this player's ID?"
```
Input: "LeBron James"
Output: Player ID "2544"
```

---

## ✅ Minimum Required API Types

**To make the app work, you need**:

1. ✅ **Player Props API** - Get what props are available
2. ✅ **Player Statistics API** - Get how players have been performing
3. ✅ **Team Statistics API** - Get opponent difficulty
4. ✅ **Player Lookup API** - Convert names to IDs

**That's it!** These 4 API types cover everything.

---

## 🔄 How They Work Together

```
1. Player Props API
   ↓
   "Get all available props"
   ↓
   Extract: Player names, stat types, lines
   
2. Player Lookup API
   ↓
   "Convert player names to IDs"
   ↓
   "LeBron James" → ID "2544"
   
3. Player Statistics API
   ↓
   "Get player's last 20 games"
   ↓
   Calculate averages, trends
   
4. Team Statistics API
   ↓
   "Get opponent's defensive stats"
   ↓
   Calculate matchup difficulty
   
5. Compute Probabilities
   ↓
   Combine all data
   → Calculate Over/Under probabilities
   → Generate recommendations
```

---

## 🎯 Can You Replace Providers?

**Yes!** You can replace any provider as long as the API type provides the same data:

### **Player Props API**
- ✅ PrizePicks (current)
- ✅ Could use: DraftKings, FanDuel, BetMGM, etc.
- **Requirement**: Must provide player props with lines

### **Player Statistics API**
- ✅ NBA API (current)
- ✅ BallDontLie (fallback)
- ✅ Could use: ESPN API, TheSportsDB, API-Basketball, etc.
- **Requirement**: Must provide player game logs

### **Team Statistics API**
- ✅ NBA API (current)
- ✅ Could use: ESPN API, TheSportsDB, etc.
- **Requirement**: Must provide team defensive metrics

### **Player Lookup API**
- ✅ NBA API (current)
- ✅ Could use: Any player database
- **Requirement**: Must map player names to IDs

---

## 📝 Summary

**You need 4 API types**:
1. **Player Props API** - Get betting lines
2. **Player Statistics API** - Get game logs
3. **Team Statistics API** - Get opponent stats
4. **Player Lookup API** - Convert names to IDs

**Current providers** (all free):
- PrizePicks (props)
- NBA API (stats + lookup)
- BallDontLie (stats fallback)

**You can replace any provider** as long as it provides the same type of data!

---

*Last Updated: January 2025*

