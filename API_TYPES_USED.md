# Types of APIs Used in This Project 🏀

## 📊 Overview

This project uses **3 main types of APIs**:

1. **Player Props API** (PrizePicks) - Betting lines/props
2. **Player Statistics API** (NBA API / BallDontLie) - Game logs and stats
3. **Team Statistics API** (NBA API) - Opponent defensive metrics

---

## 1. **Player Props API** 🎯

### **Source**: PrizePicks
### **Type**: Betting/Sportsbook API

**What it provides**:
- Player prop betting lines (e.g., "LeBron James Over/Under 25.5 points")
- Current odds and lines
- Player names and stat types
- Game information
- Line updates in real-time

**Data Structure**:
```json
{
  "playerName": "LeBron James",
  "statType": "Points",
  "line": 25.5,
  "direction": "Over",
  "gameInfo": {...}
}
```

**Used for**: 
- Getting all available props to evaluate
- Finding which players have props
- Getting current betting lines

**API Endpoint**: 
- `https://partner-api.prizepicks.com/projections`
- `https://api.prizepicks.com/projections` (fallback)

---

## 2. **Player Statistics API** 📈

### **Source**: NBA API (primary) / BallDontLie (fallback)
### **Type**: Sports Statistics API

**What it provides**:
- **Player game logs** (last 20 games)
- **Per-game statistics**:
  - Points (PTS)
  - Rebounds (REB)
  - Assists (AST)
  - 3-pointers made (FG3M)
  - Steals (STL)
  - Blocks (BLK)
  - Turnovers (TOV)
  - Field goal attempts (FGA)
  - Free throw attempts (FTA)
  - Minutes played (MIN)
- **Game dates and matchups**
- **Win/Loss records**

**Data Structure**:
```json
{
  "GAME_DATE": "2025-01-15",
  "PTS": 28.0,
  "REB": 8.0,
  "AST": 10.0,
  "FG3M": 3.0,
  "STL": 1.0,
  "BLK": 0.0,
  "TOV": 2.0,
  "MATCHUP": "LAL vs. BOS",
  "WL": "W"
}
```

**Used for**:
- Calculating player averages
- Building statistical models
- Computing probabilities
- Historical performance analysis

**API Endpoints**:
- **NBA API**: `playergamelog.PlayerGameLog(player_id, season)`
- **BallDontLie**: `https://www.balldontlie.io/api/v1/stats`

---

## 3. **Team Statistics API** 🏀

### **Source**: NBA API
### **Type**: Team Performance API

**What it provides**:
- **Defensive Rating** (opponent points allowed per 100 possessions)
- **Pace** (possessions per game)
- **Team defensive metrics**

**Data Structure**:
```json
{
  "team_id": 1610612737,
  "defensive_rating": 108.5,
  "pace": 98.2
}
```

**Used for**:
- Opponent analysis
- Adjusting projections based on matchup difficulty
- Context factors (e.g., "Playing against tough defense")

**API Endpoint**:
- `leaguedashteamstats.LeagueDashTeamStats(season, measure_type_detailed_defense)`

---

## 4. **Player Lookup API** 🔍

### **Source**: NBA API (static data)
### **Type**: Reference Data API

**What it provides**:
- Player names and IDs
- Team affiliations
- Player metadata

**Used for**:
- Converting PrizePicks player names → NBA player IDs
- Building player index
- Name matching/normalization

**API Endpoint**:
- `nba_api.stats.static.players.get_players()` (cached locally)

---

## 📋 API Call Flow

### **When you visit the website**:

```
1. PrizePicks API
   ↓
   Get all player props (7,000+ props)
   ↓
   Extract unique players (~200-300 players)
   
2. NBA API (Player Statistics)
   ↓
   For each player:
   - Fetch last 20 game logs
   - Calculate averages
   - Build statistical model
   
3. NBA API (Team Statistics)
   ↓
   For each opponent:
   - Fetch defensive rating
   - Fetch pace
   - Calculate matchup difficulty
   
4. Compute Probabilities
   ↓
   Use game logs + opponent stats
   → Calculate probability of Over/Under
   → Generate EV (Expected Value)
   → Make recommendation
```

---

## 🎯 Data Types by Category

### **Betting Data** (PrizePicks)
- ✅ Player props
- ✅ Betting lines
- ✅ Odds
- ✅ Game information

### **Player Performance Data** (NBA API / BallDontLie)
- ✅ Game logs
- ✅ Per-game statistics
- ✅ Season averages
- ✅ Recent form (last 5, last 10, last 20 games)

### **Team Performance Data** (NBA API)
- ✅ Defensive ratings
- ✅ Pace metrics
- ✅ Team statistics

### **Reference Data** (NBA API)
- ✅ Player names/IDs
- ✅ Team information
- ✅ Season information

---

## 🔄 API Hierarchy (Fallback System)

```
Primary: NBA API (Player Statistics)
    ↓ (if fails)
Fallback: BallDontLie API (Player Statistics)
    ↓ (if fails)
Use cached data (if available)
    ↓ (if no cache)
Return "insufficient data"
```

---

## 📊 Summary Table

| API Type | Source | Purpose | Data Provided |
|----------|--------|---------|---------------|
| **Player Props** | PrizePicks | Get betting lines | Props, lines, odds |
| **Player Stats** | NBA API / BallDontLie | Get game logs | Points, rebounds, assists, etc. |
| **Team Stats** | NBA API | Get opponent metrics | Defensive rating, pace |
| **Player Lookup** | NBA API | Find player IDs | Names, IDs, teams |

---

## 🎯 What Each API Type Does

### **1. PrizePicks API** → "What props are available?"
- Shows all available player props
- Current betting lines
- Which players have props today

### **2. NBA API (Player Stats)** → "How has this player been performing?"
- Last 20 games statistics
- Recent averages
- Historical performance

### **3. NBA API (Team Stats)** → "How tough is the opponent?"
- Opponent defensive strength
- Game pace
- Matchup difficulty

### **4. Combined** → "Should I bet Over or Under?"
- Uses all data to calculate probabilities
- Generates EV (Expected Value)
- Makes betting recommendations

---

*Last Updated: January 2025*

