# Quick Deploy Guide - Get Your Website Online in 5 Minutes 🚀

## Easiest Option: Railway.app (Recommended)

### Step 1: Push to GitHub
```bash
cd /Users/ryanqazwsx/.cursor/projects/Users-ryanqazwsx-nba-betting-platform/nba-prop-evaluator
git init  # if not already a git repo
git add .
git commit -m "Ready for deployment"
git remote add origin YOUR_GITHUB_REPO_URL
git push -u origin main
```

### Step 2: Deploy on Railway
1. Go to https://railway.app
2. Sign up with GitHub
3. Click **"New Project"** → **"Deploy from GitHub repo"**
4. Select your repository
5. Railway auto-detects FastAPI and deploys!

### Step 3: Add Environment Variables
In Railway dashboard:
- Go to your project → **Variables**
- Add:
  - `API_SPORTS_KEY` = your API key
  - `ODDS_API_KEY` = your API key
  - `OPENBLAS_NUM_THREADS` = 1
  - `OMP_NUM_THREADS` = 1
  - `SCIPY_THREADING` = 0

### Step 4: Get Your URL
Railway gives you: `your-app.railway.app`

**Done!** Your website is live! 🎉

---

## Alternative: Render.com (Free Tier)

1. Go to https://render.com
2. Sign up with GitHub
3. **New** → **Web Service**
4. Connect your repo
5. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Add environment variables
7. Deploy!

**Free URL**: `your-app.onrender.com`

---

## Connect Custom Domain (Optional)

After deployment:

1. **Buy a domain** (if you don't have one):
   - Namecheap: $10-15/year
   - Cloudflare: $8-10/year (cheapest)

2. **In Railway/Render dashboard**:
   - Go to **Settings** → **Custom Domain**
   - Add your domain
   - Update DNS records (platform tells you what to add)

3. **SSL Certificate**: Automatically provided (free HTTPS)

---

## What Gets Deployed

✅ FastAPI backend (API)
✅ Frontend UI (HTML/CSS/JS)
✅ All calculations and models
✅ Everything runs in the cloud

**You don't need your computer running!**

---

## Cost

- **Railway**: Free tier (limited), $5-20/month for production
- **Render**: Free (spins down), $7/month for always-on
- **Custom Domain**: $8-15/year (optional)

**Total**: $0-20/month depending on platform

---

## Quick Start Command

```bash
# 1. Push to GitHub
git add .
git commit -m "Ready for deployment"
git push

# 2. Go to railway.app and deploy
# 3. Add environment variables
# 4. Done!
```

---

*Your website will be live at a `.railway.app` or `.onrender.com` URL!*

