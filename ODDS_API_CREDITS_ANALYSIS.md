# The Odds API Credits Analysis 💳

## How The Odds API Credits Work

**Important**: The Odds API uses a credit system where:
- Different endpoints cost different credits
- Player props typically cost **1 credit per request**
- Some endpoints may cost more

---

## Your Current Usage (PrizePicks)

**What you fetch:**
- ~7,000 total props from PrizePicks
- Filtered to ~2,000-3,000 props (after category filtering)
- ~200-300 unique players

**API Calls:**
- PrizePicks: ~1-5 calls (pagination)
- No credits needed (free, unofficial API)

---

## If You Switch to The Odds API

### **Scenario 1: Fetch All Player Props**

**How it works:**
- The Odds API provides player props from multiple sportsbooks
- You'd need to fetch props for each player or game

**Estimated Credits Needed:**

**Option A: Fetch by Game (Recommended)**
- NBA games per day: ~5-15 games
- Credits per game (player props): ~1-2 credits
- **Total per day: ~5-30 credits**
- **Total per month: ~150-900 credits**

**Option B: Fetch by Player**
- Unique players: ~200-300
- Credits per player: ~1 credit
- **Total per startup: ~200-300 credits**
- **Total per month: ~6,000-9,000 credits** (if fetching daily)

**Option C: Fetch All NBA Player Props (Single Call)**
- If The Odds API has a "get all NBA player props" endpoint
- Credits per call: ~1-5 credits
- **Total per startup: ~1-5 credits**
- **Total per month: ~30-150 credits**

---

## ⚠️ **500 Credits Analysis**

### **If you fetch by game (Option A):**
- ✅ **500 credits/month is ENOUGH**
- Daily: ~5-30 credits
- Monthly: ~150-900 credits
- **You'd use 30-180% of free tier** (might need to upgrade)

### **If you fetch by player (Option B):**
- ❌ **500 credits/month is NOT ENOUGH**
- Per startup: ~200-300 credits
- Monthly: ~6,000-9,000 credits
- **You'd need 20K plan ($30/month)**

### **If you fetch all at once (Option C):**
- ✅ **500 credits/month is MORE THAN ENOUGH**
- Per startup: ~1-5 credits
- Monthly: ~30-150 credits
- **You'd use only 6-30% of free tier** ✅

---

## 🎯 **Key Question: How Does The Odds API Work?**

**You need to check:**
1. Does The Odds API have a "get all NBA player props" endpoint?
2. Or do you need to fetch props per game/player?
3. How many credits does each endpoint cost?

**Most likely scenario:**
- The Odds API probably has endpoints like:
  - `/odds?sport=basketball_nba&markets=player_props` (1-5 credits)
  - Or `/odds?sport=basketball_nba&eventId=12345&markets=player_props` (1 credit per game)

---

## 📊 **Recommendation**

### **Start with FREE tier (500 credits):**

**If The Odds API has a "get all NBA props" endpoint:**
- ✅ **500 credits is PLENTY**
- You'd use ~30-150 credits/month
- **Keep the free tier!**

**If you need to fetch per game:**
- ⚠️ **500 credits might be tight**
- You'd use ~150-900 credits/month
- **Try free tier first, upgrade if needed**

**If you need to fetch per player:**
- ❌ **500 credits is NOT enough**
- You'd need 6,000-9,000 credits/month
- **Start with 20K plan ($30/month)**

---

## 💡 **Best Strategy**

1. **Start with FREE tier (500 credits)**
2. **Test how many credits you actually use**
3. **If you exceed 500 credits → Upgrade to 20K ($30/month)**

**Why this works:**
- Free tier lets you test
- You'll know exactly how many credits you need
- Then decide if you need to upgrade

---

## 🔍 **How to Check Your Usage**

**After switching to The Odds API:**
1. Monitor your credit usage in their dashboard
2. Track how many credits per startup
3. Calculate monthly usage
4. Upgrade if needed

**Expected usage:**
- **Best case**: 30-150 credits/month (if bulk endpoint exists)
- **Worst case**: 6,000-9,000 credits/month (if per-player fetching)

---

## ✅ **Final Answer**

**Is 500 credits enough?**

**Maybe** - It depends on:
- How The Odds API structures their endpoints
- Whether they have a "get all props" bulk endpoint
- Or if you need to fetch per game/player

**My recommendation:**
1. **Start with FREE tier (500 credits)**
2. **Test it for a week**
3. **Check your actual usage**
4. **Upgrade to 20K ($30) if you exceed 500 credits**

**Most likely outcome:**
- If bulk endpoint exists: ✅ 500 credits is enough
- If per-game fetching: ⚠️ Might need 20K plan
- If per-player fetching: ❌ Definitely need 20K plan

---

*Last Updated: January 2025*

